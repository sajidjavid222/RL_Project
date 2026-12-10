"""L2F visual demo (from the l2f README): 8 drones flown by the pretrained Raptor policy.

Usage:
    1. In one terminal:  ui-server
    2. Open http://localhost:13337 (stays white until this script connects)
    3. In another terminal:  python3 ui_demo.py
"""
from copy import copy
import numpy as np
import asyncio, websockets, json
import l2f
from l2f import vector8 as vector
from foundation_policy import Raptor

N_EPISODES = 3
STEPS_PER_EPISODE = 500  # 5 s of simulated flight each

policy = Raptor()
device = l2f.Device()
rng = vector.VectorRng()
env = vector.VectorEnvironment()
ui = l2f.UI()
params = vector.VectorParameters()
state = vector.VectorState()
observation = np.zeros((env.N_ENVIRONMENTS, env.OBSERVATION_DIM), dtype=np.float32)
next_state = vector.VectorState()

vector.initialize_rng(device, rng, 0)
vector.initialize_environment(device, env)
vector.sample_initial_parameters(device, env, params, rng)


async def render(websocket, state, action):
    ui_state = copy(state)
    for i, s in enumerate(ui_state.states):
        s.position[0] += i * 0.1  # spacing for visualization
    state_action_message = vector.set_state_action_message(device, env, params, ui, ui_state, action)
    await websocket.send(state_action_message)


async def main():
    uri = "ws://localhost:13337/backend"  # connection to the UI server
    async with websockets.connect(uri) as websocket:
        handshake = json.loads(await websocket.recv())
        assert handshake["channel"] == "handshake"
        ui.ns = handshake["data"]["namespace"]
        await websocket.send(vector.set_ui_message(device, env, ui))
        await websocket.send(vector.set_parameters_message(device, env, params, ui))
        await asyncio.sleep(1)
        for episode in range(N_EPISODES):
            print(f"episode {episode + 1}/{N_EPISODES}")
            vector.sample_initial_state(device, env, params, state, rng)
            await render(websocket, state, np.zeros((env.N_ENVIRONMENTS, 4)))
            await asyncio.sleep(2)
            policy.reset()
            for _ in range(STEPS_PER_EPISODE):
                vector.observe(device, env, params, state, observation, rng)
                action = policy.evaluate_step(observation[:, :22])
                dts = vector.step(device, env, params, state, action, next_state, rng)
                state.assign(next_state)
                await render(websocket, state, action)
                await asyncio.sleep(dts[-1])


if __name__ == "__main__":
    asyncio.run(main())
