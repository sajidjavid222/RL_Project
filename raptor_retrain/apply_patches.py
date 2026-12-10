#!/usr/bin/env python3
"""Changes to the copy of rl_tools in this folder, so RAPTOR trains for this drone. Never touches crazyflie-controller."""
import os, sys
R = os.path.expanduser("~/RL_Project/raptor_retrain/rl_tools")
def sub(path, pairs):
    p = os.path.join(R, path); s = open(p).read()
    for old, new in pairs:
        if new in s:
            continue                                  # already applied
        if old not in s:
            sys.exit(f"{path}: pattern not found:\n{old}")
        s = s.replace(old, new)
    open(p, "w").write(s); print("patched", path)

# 1. the student sees what the firmware feeds it: error from the reference, plus a per-episode heading error
sub("src/raptor/post_training/environment.h", [
    ("observation::Position<observation::PositionSpecification<T, TI,",
     "observation::TrajectoryTrackingPosition<observation::TrajectoryTrackingPositionSpecification<T, TI,"),
    ("observation::OrientationRotationMatrix<observation::OrientationRotationMatrixSpecification<T, TI,",
     "observation::OrientationRotationMatrix<observation::OrientationRotationMatrixSpecificationYawError<T, TI,"),
    ("observation::LinearVelocity<observation::LinearVelocitySpecification<T, TI,",
     "observation::TrajectoryTrackingLinearVelocity<observation::TrajectoryTrackingLinearVelocitySpecification<T, TI,"),
])
sub("include/rl_tools/rl/environments/l2f/multirotor.h", [
    ("""        struct OrientationRotationMatrixSpecification{
            using T = T_T;
            using TI = T_TI;
            using NEXT_COMPONENT = T_NEXT_COMPONENT;
            static constexpr bool PRIVILEGED = false;
        };
""", """        struct OrientationRotationMatrixSpecification{
            using T = T_T;
            using TI = T_TI;
            using NEXT_COMPONENT = T_NEXT_COMPONENT;
            static constexpr bool PRIVILEGED = false;
            static constexpr bool YAW_ERROR = false;
        };
        template <typename T_T, typename T_TI, typename T_NEXT_COMPONENT = LastComponent<T_TI>>
        struct OrientationRotationMatrixSpecificationYawError: OrientationRotationMatrixSpecification<T_T, T_TI, T_NEXT_COMPONENT>{
            static constexpr bool YAW_ERROR = true;   // raptor_retrain: the estimator's heading is off by a per-episode angle
        };
"""),
])
sub("include/rl_tools/rl/environments/l2f/operations_generic/40_observe.h", [
    ("""            using OBSERVATION = observation::OrientationRotationMatrix<OBSERVATION_SPEC>;
            static_assert(OBS_SPEC::COLS >= OBSERVATION::CURRENT_DIM);
            static_assert(OBS_SPEC::ROWS == 1);
            const typename SPEC::T* q = state.orientation;
""", """            using OBSERVATION = observation::OrientationRotationMatrix<OBSERVATION_SPEC>;
            static_assert(OBS_SPEC::COLS >= OBSERVATION::CURRENT_DIM);
            static_assert(OBS_SPEC::ROWS == 1);
            const typename SPEC::T* q = state.orientation;
            typename SPEC::T q_yaw_error[4];
            if constexpr(OBSERVATION_SPEC::YAW_ERROR){  // raptor_retrain: q_observed = q_z(psi) * q
                T half = parameters.domain_randomization.orientation_offset_angle_max / 2;
                T c = math::cos(device.math, half), s = math::sin(device.math, half);
                q_yaw_error[0] = c * q[0] - s * q[3];
                q_yaw_error[1] = c * q[1] - s * q[2];
                q_yaw_error[2] = c * q[2] + s * q[1];
                q_yaw_error[3] = c * q[3] + s * q[0];
                q = q_yaw_error;
            }
"""),
])
sub("include/rl_tools/rl/environments/l2f/operations_generic/10_sample_initial_parameters.h", [
    ("""            fill(device, env, parameters.trajectory_parameters, parameters.trajectory, rng);
        }
""", """            fill(device, env, parameters.trajectory_parameters, parameters.trajectory, rng);
#ifdef RAPTOR_RETRAIN_YAW_ERROR_MAX  // raptor_retrain: this episode's heading error, read only by the student's observation
            parameters.domain_randomization.orientation_offset_angle_max = random::uniform_real_distribution(device.random, (typename SPEC::T)(-RAPTOR_RETRAIN_YAW_ERROR_MAX), (typename SPEC::T)(RAPTOR_RETRAIN_YAW_ERROR_MAX), rng);
#endif
        }
"""),
])

# 2. teachers: stop earlier (the pilot plateaued by ~500k steps; this also halves the replay buffer)
sub("src/raptor/pre_training/config.h", [
    ("static constexpr TI STEP_LIMIT = 1000000;",
     """#ifdef RAPTOR_STEP_LIMIT
            static constexpr TI STEP_LIMIT = RAPTOR_STEP_LIMIT;
#else
            static constexpr TI STEP_LIMIT = 500000;
#endif"""),
])

# 3. distillation: the teacher always sees the truth, the student sees noise; keep each teacher's own start conditions
sub("src/raptor/post_training/helper.h", [
    ("""template <typename T>
struct TeacherMeta{""", """#ifndef RAPTOR_NOISE_POSITION  // raptor_retrain: per-step standard deviations at 100 Hz, measured in hover
#define RAPTOR_NOISE_POSITION 0.007
#define RAPTOR_NOISE_ORIENTATION 0.01
#define RAPTOR_NOISE_VELOCITY 0.03
#define RAPTOR_NOISE_GYRO 0.05
#endif
template <typename T>
struct TeacherMeta{"""),
    ("""    auto init_old = base_env.parameters.mdp.init; // legacy for v3, remove for next run
    base_env.parameters = parameters;
    base_env.parameters.mdp.init = init_old;
""", """    base_env.parameters = parameters;
    if constexpr(ENVIRONMENT::Observation::DIM == 22){  // raptor_retrain: the student (teachers also see rotor speeds: 26); noise measured on this drone
        base_env.parameters.mdp.observation_noise.position = RAPTOR_NOISE_POSITION;
        base_env.parameters.mdp.observation_noise.orientation = RAPTOR_NOISE_ORIENTATION;
        base_env.parameters.mdp.observation_noise.linear_velocity = RAPTOR_NOISE_VELOCITY;
        base_env.parameters.mdp.observation_noise.angular_velocity = RAPTOR_NOISE_GYRO;
    }
"""),
    ("""        typename ENVIRONMENT::Parameters env_eval_parameters = get(device, data.parameters, episode_i);
        TI current_step_i;
""", """        typename ENVIRONMENT::Parameters env_eval_parameters = get(device, data.parameters, episode_i);
        auto env_eval_parameters_teacher = env_eval_parameters;  // raptor_retrain: labels come from the true state
        env_eval_parameters_teacher.mdp.observation_noise.position = 0;
        env_eval_parameters_teacher.mdp.observation_noise.orientation = 0;
        env_eval_parameters_teacher.mdp.observation_noise.linear_velocity = 0;
        env_eval_parameters_teacher.mdp.observation_noise.angular_velocity = 0;
        TI current_step_i;
"""),
    ("rlt::observe(device, env_eval, env_eval_parameters, state, TEACHER_OBSERVATION{}, observation_teacher, rng);",
     """rlt::observe(device, env_eval, env_eval_parameters_teacher, state, TEACHER_OBSERVATION{}, observation_teacher, rng);
            {   // raptor_retrain: the teacher sees a consistent world turned by the episode's heading error, so it holds the
                // ESTIMATED yaw at zero (the student keeps its yaw loop) and still tilts in the true direction.
                // Layout: position error 0-2, rotation matrix 3-11 (row major), velocity error 12-14.
                T psi = env_eval_parameters.domain_randomization.orientation_offset_angle_max;
                T c = rlt::math::cos(device.math, psi), s = rlt::math::sin(device.math, psi);
                auto turn = [&](TI i, TI j){
                    T a = rlt::get(observation_teacher, 0, i), b = rlt::get(observation_teacher, 0, j);
                    rlt::set(observation_teacher, 0, i, c * a - s * b);
                    rlt::set(observation_teacher, 0, j, s * a + c * b);
                };
                turn(0, 1); turn(3, 6); turn(4, 7); turn(5, 8); turn(12, 13);
            }"""),
])
sub("src/raptor/post_training/config.h", [
    ("constexpr TI EPOCH_TEACHER_FORCING = 10;", """#ifdef RAPTOR_TF_EPOCHS
constexpr TI EPOCH_TEACHER_FORCING = RAPTOR_TF_EPOCHS;
#else
constexpr TI EPOCH_TEACHER_FORCING = 10;
#endif"""),
    ("constexpr TI N_EPOCH = 1000;", """#ifdef RAPTOR_N_EPOCH
constexpr TI N_EPOCH = RAPTOR_N_EPOCH;
#else
constexpr TI N_EPOCH = 1000;
#endif"""),
])
sub("src/raptor/post_training/main.cpp", [
    ('checkpoint_path.experiment = "2025-04-16_20-10-58";', 'checkpoint_path.experiment = "cf34";'),
    ("""                mean_position[dim_i] /= num_positions;
            }
""", """                mean_position[dim_i] /= num_positions;
            }
            {   // raptor_retrain: on an axis where the reference moves, the mean error is lag, not a steady bias
                const auto& reference = teacher_parameters[teacher_i].trajectory_parameters.parameters.lissajous;
                const T amplitude[3] = {reference.A, reference.B, reference.C};
                if (amplitude[dim_i] != 0){
                    mean_position[dim_i] = 0;
                }
            }
"""),
    ("""    rlt::reset_optimizer_state(device, actor_optimizer, actor);
""", """    rlt::init(device, actor_optimizer);  // raptor_retrain: missing upstream, Adam's settings were uninitialised and the first step gave NaN
    rlt::reset_optimizer_state(device, actor_optimizer, actor);
"""),
    ("""            std::cerr << "Mean return (" << result.returns_mean << ") too low for " << checkpoint_path.checkpoint_path << std::endl;
            return 1;
""", """            std::cerr << "Mean return (" << result.returns_mean << ") too low for " << cpp_copy.checkpoint_path << " (kept)" << std::endl;  // raptor_retrain: one weak teacher must not end the run
"""),
    ("""            rlt::copy(device, device, actor, best_actor);
            std::cout << "Best return: " << best_return << std::endl;
""", """            rlt::copy(device, device, actor, best_actor);
            std::cout << "Best return: " << best_return << std::endl;
            if (epoch_i % 10 == 0 || epoch_i > EPOCH_TEACHER_FORCING + 50) {  // raptor_retrain: an interrupted run still leaves its best policy
                auto best_path = run_path / "best";
                std::filesystem::create_directories(best_path);
                rlt::rl::loop::steps::checkpoint::save<DYNAMIC_ALLOCATION, ENVIRONMENT, CHECKPOINT_PARAMETERS>(device, best_path.string(), best_actor, rng);
            }
"""),
    ("""        auto target_path = run_path / "checkpoints" / std::to_string(epoch_i);
        if (!std::filesystem::exists(target_path)){
            std::filesystem::create_directories(target_path);
        }
        rlt::rl::loop::steps::checkpoint::save<DYNAMIC_ALLOCATION, ENVIRONMENT, CHECKPOINT_PARAMETERS>(device, target_path.string(), actor, rng);
""", """        if (epoch_i % 25 == 0){  // raptor_retrain: was every epoch
            auto target_path = run_path / "checkpoints" / std::to_string(epoch_i);
            if (!std::filesystem::exists(target_path)){
                std::filesystem::create_directories(target_path);
            }
            rlt::rl::loop::steps::checkpoint::save<DYNAMIC_ALLOCATION, ENVIRONMENT, CHECKPOINT_PARAMETERS>(device, target_path.string(), actor, rng);
        }
"""),
    ("""        for (const auto& entry : std::filesystem::directory_iterator(registry_path)) {
            if (entry.is_regular_file()){
                std::string file_name_without_extension""", """        if (epoch_i % 10 == 0) for (const auto& entry : std::filesystem::directory_iterator(registry_path)) {  // raptor_retrain: was every epoch
            if (entry.is_regular_file()){
                std::string file_name_without_extension"""),
])
print("all patches applied")
