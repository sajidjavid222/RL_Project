#!/usr/bin/env python3
"""Convert a 'Learning to Fly in Seconds' actor checkpoint (2023 RLtools format, e.g. the paper's
learning_to_fly_controller/data/actor.h or a learning-to-fly training run's actor_*.h) into the current
RLtools checkpoint format, so it compiles into crazyflie-controller (set ACTION_HISTORY_LENGTH to match).

    python3 convert_l2f_actor.py OLD_actor.h NEW_actor.h

What it does:
  * parses the MLP (dense layers, activations, weights, biases) and the checkpoint's own example pair;
  * checks that a numpy re-implementation reproduces that example (same weights, same activation maths);
  * reorders the action-history inputs: the paper's firmware fed them oldest-first, crazyflie-controller's
    inference executor feeds them newest-first, so layer 0's history columns are reversed in time;
  * writes example inputs/outputs for the firmware's boot self-test, computed with the converted weights.
"""
import argparse
import re
import sys

import numpy as np

W = "RL_TOOLS_NAMESPACE_WRAPPER ::rl_tools"
SEQ, BATCH = 8, 2  # example data for the boot self-test (it uses the first 5 steps of 2 sequences)


def activation(name, x):
    if name == "FAST_TANH":  # rl_tools math::fast_tanh
        x = np.clip(x, -3.0, 3.0)
        return x * (27 + x * x) / (27 + 9 * x * x)
    if name == "TANH":
        return np.tanh(x)
    if name == "RELU":
        return np.maximum(x, 0)
    if name == "SIGMOID":
        return 1 / (1 + np.exp(-x))
    if name == "IDENTITY":
        return x
    raise ValueError(f"unsupported activation {name}")


def forward(layers, x):
    x = np.asarray(x, dtype=np.float32)
    for weights, biases, act in layers:
        x = activation(act, x @ weights.T + biases).astype(np.float32)
    return x


def parse_old(path):
    src = open(path).read()
    arrays = [(np.frombuffer(bytes(int(b) for b in body.split(",") if b.strip()), dtype="<f4"), int(r), int(c))
              for body, r, c in re.findall(r"memory\[\] = \{([^}]*)\};\s*using CONTAINER_SPEC = [^<]*<float, "
                                           r"unsigned long, (\d+), (\d+),", src)]
    specs = re.findall(r"dense::Specification<float, unsigned long, (\d+), (\d+), [^,]*?activation_functions::"
                       r"(?:ActivationFunction::)?(\w+)", src)
    if not specs or len(arrays) != 2 * len(specs) + 2:
        sys.exit(f"unexpected checkpoint layout: {len(specs)} dense layers, {len(arrays)} arrays")
    layers = []
    for k, (n_in, n_out, act) in enumerate(specs):
        (w, wr, wc), (b, br, bc) = arrays[2 * k], arrays[2 * k + 1]
        assert (wr, wc) == (int(n_out), int(n_in)) and (br, bc) == (1, int(n_out)), f"layer {k} shapes"
        layers.append((w.reshape(wr, wc).copy(), b.copy(), act))
    obs, act_out = arrays[-2][0].copy(), arrays[-1][0].copy()
    name = re.search(r'char name\[\] = "([^"]*)"', src)
    commit = re.search(r'char commit_hash\[\] = "([^"]*)"', src)
    return layers, obs, act_out, name.group(1) if name else "unknown", commit.group(1) if commit else ""


def history_newest_first(x, history):
    """Reverse the action-history block (oldest-first <-> newest-first) of inputs shaped (..., 18 + 4 H)."""
    x = np.array(x, dtype=np.float32, copy=True)
    block = x[..., 18:18 + 4 * history].reshape(*x.shape[:-1], history, 4)[..., ::-1, :]
    x[..., 18:18 + 4 * history] = block.reshape(*x.shape[:-1], 4 * history)
    return x


def hexf(v):
    return float(np.float32(v)).hex() + "f"


def array(values):
    return ", ".join(hexf(v) for v in np.asarray(values, dtype=np.float32).ravel())


def tensor(shape_dims, values, indent):
    pad = " " * indent
    dims = ", ".join(str(d) for d in shape_dims)
    return (f"{pad}constexpr float memory[] = {{{array(values)}}};\n"
            f"{pad}using SHAPE = {W}::tensor::Shape<unsigned long, {dims}>;\n"
            f"{pad}using SPEC = {W}::tensor::Specification<float, unsigned long, SHAPE, true, "
            f"{W}::tensor::RowMajorStride<SHAPE>, true>;\n"
            f"{pad}using CONTAINER_TYPE = {W}::Tensor<SPEC>;\n"
            f"{pad}constexpr CONTAINER_TYPE container = {{(float*)memory}};\n")


def parameter(kind, category, group, shape_dims, values):
    return (f"        namespace {kind} {{\n"
            f"            namespace parameters_memory {{\n"
            + tensor(shape_dims, values, 16) +
            f"            }}\n"
            f"            using TYPE_POLICY = {W}::numeric_types::Policy<float>;\n"
            f"            using PARAMETER_SPEC = {W}::nn::parameters::Plain::Specification<TYPE_POLICY, typename "
            f"parameters_memory::SPEC::TI, typename parameters_memory::SPEC::SHAPE, {W}::nn::parameters::groups::"
            f"{group}, {W}::nn::parameters::categories::{category}, true, true>;\n"
            f"            constexpr {W}::nn::parameters::Plain::Instance<PARAMETER_SPEC> parameters = "
            f"{{parameters_memory::container}};\n"
            f"        }}\n")


def write_new(path, layers, inputs, outputs, name, commit):
    n = len(layers)
    out = ["// Converted by lps_flight/convert_l2f_actor.py from a 2023 'Learning to Fly in Seconds' checkpoint:\n"
           "// same weights, action-history inputs reordered to newest-first for crazyflie-controller.\n",
           "#include <rl_tools/containers/tensor/tensor.h>\n#include <rl_tools/nn/parameters/parameters.h>\n"
           "#include <rl_tools/nn/layers/dense/layer.h>\n#include <rl_tools/numeric_types/policy.h>\n"
           "#include <rl_tools/nn_models/sequential/model.h>\n",
           "namespace rl_tools::checkpoint::actor {\n"]
    for k, (weights, biases, act) in enumerate(layers):
        group = "Input" if k == 0 else "Output" if k == n - 1 else "Normal"
        n_out, n_in = weights.shape
        out.append(f"    namespace layer_{k} {{\n" + parameter("weights", "Weights", group, (n_out, n_in), weights)
                   + parameter("biases", "Biases", group, (n_out,), biases) + "    }\n")
        out.append(
            f"    namespace layer_{k} {{\n"
            f"        using TYPE_POLICY = {W}::numeric_types::Policy<float>;\n"
            f"        using CONFIG = {W}::nn::layers::dense::Configuration<TYPE_POLICY, unsigned long, {n_out}, {W}::nn::"
            f"activation_functions::ActivationFunction::{act}, {W}::nn::layers::dense::DefaultInitializer<TYPE_POLICY, "
            f"unsigned long>, {W}::nn::parameters::groups::{group}>;\n"
            f"        using TEMPLATE = {W}::nn::layers::dense::BindConfiguration<CONFIG>;\n"
            f"        using INPUT_SHAPE = {W}::tensor::Shape<unsigned long, {SEQ}, {BATCH}, {n_in}>;\n"
            f"        using CAPABILITY = {W}::nn::capability::Forward<true, true>;\n"
            f"        using TYPE = {W}::nn::layers::dense::Layer<CONFIG, CAPABILITY, INPUT_SHAPE>;\n"
            f"        constexpr TYPE module = {{weights::parameters, biases::parameters}};\n"
            f"        template <typename T_TYPE = TYPE>\n"
            f"        constexpr T_TYPE factory = {{weights::parameters, biases::parameters}};\n"
            f"        template <typename T_TYPE = TYPE>\n"
            f"        constexpr T_TYPE factory_function(){{return T_TYPE{{weights::parameters, biases::parameters}};}}\n"
            f"    }}\n")
    chain = ", ".join(f"layer_{k}::TEMPLATE" for k in range(n))

    def assign(template_arg, call=""):
        return "".join(
            f"        {W}::get<{k}>(m.layers) = layer_{k}::{'factory_function' if call else 'factory'}<typename "
            f"{W}::utils::tuple_element<{k}, typename {template_arg}::SPEC::LAYER_SPECS>::type::CONTENT>{call};\n"
            for k in range(n))
    out.append(
        f"    namespace model_definition {{\n"
        f"        using CAPABILITY = {W}::nn::capability::Forward<true, true>;\n"
        f"        using MODULE_CHAIN = {W}::nn_models::sequential::Module<{chain}>;\n"
        f"        using MODEL = typename {W}::nn_models::sequential::Build<CAPABILITY, MODULE_CHAIN, layer_0::INPUT_SHAPE>;\n"
        f"    }}\n"
        f"    using TYPE = model_definition::MODEL;\n"
        f"    using TEMPLATE = model_definition::MODULE_CHAIN;\n"
        f"    constexpr TYPE module = [](){{\n        TYPE m{{}};\n" + assign("TYPE") + "        return m;\n    }();\n"
        f"    template <typename T_TYPE = TYPE>\n"
        f"    constexpr T_TYPE factory = [](){{\n        T_TYPE m{{}};\n" + assign("T_TYPE") + "        return m;\n    }();\n"
        f"    template <typename T_TYPE = TYPE>\n"
        f"    constexpr T_TYPE factory_function(){{\n        T_TYPE m{{}};\n" + assign("T_TYPE", "()") +
        "        return m;\n    }\n}\n")
    for kind, values in (("inputs", inputs), ("outputs", outputs)):
        out.append(f"namespace rl_tools::checkpoint::example::{kind}{{\nnamespace _0 {{\n"
                   + tensor(values.shape, values, 4) + "}\n}\n")
    out.append(f'namespace rl_tools::checkpoint::meta{{\n   char name[] = "{name}";\n'
               f'   char commit_hash[] = "{commit}";\n}}\n')
    with open(path, "w") as f:
        f.write("".join(out))


def example_inputs(obs_new, history, rng):
    """Self-test inputs: the checkpoint's own observation plus plausible random flight states."""
    x = np.zeros((SEQ, BATCH, 18 + 4 * history), dtype=np.float32)
    for s in range(SEQ):
        for b in range(BATCH):
            q = rng.normal(size=4) * [1, 0.2, 0.2, 0.2] + [3, 0, 0, 0]
            qw, qx, qy, qz = q / np.linalg.norm(q)
            rot = [1 - 2 * qy * qy - 2 * qz * qz, 2 * qx * qy - 2 * qw * qz, 2 * qx * qz + 2 * qw * qy,
                   2 * qx * qy + 2 * qw * qz, 1 - 2 * qx * qx - 2 * qz * qz, 2 * qy * qz - 2 * qw * qx,
                   2 * qx * qz - 2 * qw * qy, 2 * qy * qz + 2 * qw * qx, 1 - 2 * qx * qx - 2 * qy * qy]
            x[s, b] = np.concatenate([rng.uniform(-0.5, 0.5, 3), rot, rng.uniform(-1, 1, 3), rng.uniform(-2, 2, 3),
                                      np.clip(rng.normal(0.3, 0.2, 4 * history), -1, 1)])
    x[0, 0] = obs_new
    return x


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("old", help="2023-format actor.h")
    p.add_argument("new", help="output: current-format actor.h for crazyflie-controller")
    p.add_argument("--name-prefix", default="l2f-paper/", help="prefix for the checkpoint name printed at boot")
    args = p.parse_args()

    layers, obs, act_ref, name, commit = parse_old(args.old)
    n_in = layers[0][0].shape[1]
    history = (n_in - 18) // 4
    print(f"checkpoint {name}")
    print("network: " + " -> ".join([str(n_in)] + [f"{w.shape[0]} ({a})" for w, _, a in layers])
          + f", {sum(w.size + b.size for w, b, _ in layers):,} parameters, action history {history}")
    diff = float(np.abs(forward(layers, obs[None])[0] - act_ref).max())
    print(f"reproduces the checkpoint's own example: max |diff| = {diff:.2e}")
    if diff > 1e-5:
        sys.exit("numpy re-implementation does not match the checkpoint - not converting")

    new_layers = list(layers)  # reversing layer 0's history columns undoes the reversed input order
    new_layers[0] = (history_newest_first(layers[0][0], history), layers[0][1], layers[0][2])
    rng = np.random.default_rng(0)
    probe = rng.normal(size=(64, n_in)).astype(np.float32)
    same = float(np.abs(forward(new_layers, history_newest_first(probe, history)) - forward(layers, probe)).max())
    print(f"newest-first conversion gives the same outputs: max |diff| = {same:.2e}")
    if same > 1e-5:
        sys.exit("history reordering check failed - not converting")

    inputs = example_inputs(history_newest_first(obs, history), history, rng)
    outputs = forward(new_layers, inputs)
    write_new(args.new, new_layers, inputs, outputs, args.name_prefix + name, commit)
    print(f"wrote {args.new} (self-test example {inputs.shape} -> {outputs.shape}); "
          f"build crazyflie-controller with ACTION_HISTORY_LENGTH = {history}")


if __name__ == "__main__":
    main()
