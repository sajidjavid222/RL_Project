"""L2F simulator basics: create environments, change parameters, step, get rewards, reset, plug in a policy.

    python3 l2f_basics.py

Plain numpy + the l2f package; no training library needed. The RAPTOR policy is the one in the firmware.
"""
import json

import numpy as np

import l2f
from l2f import vector8 as vector  # 8 drones simulated in parallel; vector1, vector2, ... vector8192 also exist
from foundation_policy import Raptor

device = l2f.Device()
env, params = vector.VectorEnvironment(), vector.VectorParameters()
state, next_state, rng = vector.VectorState(), vector.VectorState(), vector.VectorRng()
vector.initialize_environment(device, env)
vector.initialize_rng(device, rng, 0)
N = env.N_ENVIRONMENTS
print(f"{N} drones | observation: {env.OBSERVATION_DIM} numbers | action: {env.ACTION_DIM} motor commands "
      f"in [-1, 1] | episode: {env.EPISODE_STEP_LIMIT} steps of 10 ms")


# ---- 1. Parameters: everything about the drone and the task is one JSON document per drone
def get_params(i=0):
    return json.loads(l2f.parameters_to_json(device, env.environments[0], params.parameters[i]))


def set_params(edit):
    """Apply `edit` (a function that changes the JSON dict) to every drone.
    sample_initial_parameters() resets everything to the defaults, so re-apply after every call to it."""
    updated = []
    for p in params.parameters:
        j = json.loads(l2f.parameters_to_json(device, env.environments[0], p))
        edit(j)
        l2f.parameters_from_json(device, env.environments[0], json.dumps(j), p)
        updated.append(p)
    params.parameters = updated


vector.sample_initial_parameters(device, env, params, rng)
p = get_params()
print(f"default drone: mass {p['dynamics']['mass']} kg, time step {p['integration']['dt']} s, "
      f"observation noise {p['mdp']['observation_noise']}")


def my_drone(j):  # example edit: 5 % heavier, LPS-like position and velocity noise
    j["dynamics"]["mass"] *= 1.05
    j["mdp"]["observation_noise"]["position"] = 0.02         # m (standard deviation)
    j["mdp"]["observation_noise"]["linear_velocity"] = 0.05  # m/s


set_params(my_drone)
p = get_params()
print(f"after set_params: mass {p['dynamics']['mass']:.4f} kg, observation noise {p['mdp']['observation_noise']}")
print(f"failure test (episode ends): {p['mdp']['termination']}\n")


# ---- 2. One episode: observe -> act -> step -> reward -> terminated
def run_episode(act, label, target=np.zeros(3), random_start=True):
    if random_start:
        vector.sample_initial_state(device, env, params, state, rng)  # up to 0.5 m off, tilted, moving
    else:
        vector.initial_state(device, env, params, state)  # level, at rest, at the origin
    obs = np.zeros((N, env.OBSERVATION_DIM), dtype=np.float32)
    rewards = np.zeros(N, dtype=np.float32)
    terminated = np.zeros(N, dtype=bool)
    failed = np.zeros(N, dtype=bool)
    total, steps = np.zeros(N), np.zeros(N)
    start = np.array([s.position for s in state.states])
    for _ in range(env.EPISODE_STEP_LIMIT):
        vector.observe(device, env, params, state, obs, rng)
        action = np.clip(act(obs), -1, 1).astype(np.float32)  # (N, 4)
        vector.step(device, env, params, state, action, next_state, rng)
        vector.reward(device, env, params, state, action, next_state, rewards, rng)
        vector.terminated(device, env, params, next_state, terminated, rng)  # the environment's failure test
        total += np.where(failed, 0.0, rewards)
        steps += ~failed
        failed |= terminated
        state.assign(next_state)
    end = np.array([s.position for s in state.states])
    ok = ~failed
    final = f"{np.linalg.norm(end[ok] - target, axis=1).mean():.3f} m" if ok.any() else "-"
    print(f"{label:>24}: {ok.sum()}/{N} never failed | {steps.mean():3.0f} steps flown on average | "
          f"reward per step {total.sum() / steps.sum():6.2f} | "
          f"distance to target {np.linalg.norm(start - target, axis=1).mean():.2f} m -> {final}")


raptor = Raptor()


def raptor_policy(obs):
    return raptor.evaluate_step(obs[:, :22])  # RAPTOR uses position, rotation, velocities + last action


raptor.reset()
run_episode(raptor_policy, "RAPTOR")

hover = 2 * p["dynamics"]["hovering_throttle_relative"] - 1
run_episode(lambda obs: np.full((N, 4), hover), "open-loop hover thrust")

# ---- 3. Flying somewhere else: the task is always "go to the origin and stop", so shift the observation
target = np.array([0.3, 0.0, 0.2])


def raptor_to_target(obs):
    o = obs[:, :22].copy()
    o[:, :3] = np.clip(o[:, :3] - target, -0.5, 0.5)  # position error, clipped like the firmware does
    return raptor.evaluate_step(o)


raptor.reset()
run_episode(raptor_to_target, "RAPTOR to (0.3, 0, 0.2)", target, random_start=False)
