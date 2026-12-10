#!/bin/bash
# Build the rl-tools learned-controller firmware for a Crazyflie 2.x on macOS.
#
#   ./build_firmware.sh                               # ../crazyflie-controller (RAPTOR)
#   ./build_firmware.sh ../crazyflie-controller-l2f   # any other copy, e.g. the Learning-to-Fly build
#
# The firmware's kconfig merge_config.sh needs GNU readlink/sed/cp, so on macOS it silently fails to merge
# the app's `config` (CONFIG_CONTROLLER_OOT=y) and the build dies with "'ControllerTypeOot' undeclared".
# We enable the out-of-tree controller in build/.config ourselves. Swap the policy by replacing
# <copy>/external/blob/actor.h (and ACTION_HISTORY_LENGTH in rl_tools_inference_executor.cpp) and re-running.
set -euo pipefail
cd "${1:-$(dirname "$0")/../crazyflie-controller}"

make cf2_defconfig > /dev/null
sed -i '' 's/^# CONFIG_CONTROLLER_OOT is not set$/CONFIG_CONTROLLER_OOT=y/' build/.config
# A full syslink queue or a checksum error between the radio chip and the main processor asserts by default, which
# halts the drone and cuts its motors in flight: drop the packet instead (the copies with bitcraze/crazyflie-firmware
# #1690 backported count them in syslink.rxDropped / chksumErr). A link that is really gone still stops the motors
# through the learned controller's 200 ms keep-alive timeout
radio_assert=$(grep -c 'config RADIO_ASSERT_ON_COM_PROBLEM' external/firmware/src/hal/src/Kconfig || true)
if [ "$radio_assert" != 0 ]; then
    sed -i '' 's/^CONFIG_RADIO_ASSERT_ON_COM_PROBLEM=y$/# CONFIG_RADIO_ASSERT_ON_COM_PROBLEM is not set/' build/.config
fi
make -j8 > build_cf2.log 2>&1 || { tail -30 build_cf2.log; echo "build failed - full log: $PWD/build_cf2.log"; exit 1; }
grep -q '^CONFIG_CONTROLLER_OOT=y' build/.config || { echo "CONFIG_CONTROLLER_OOT is not set"; exit 1; }
if [ "$radio_assert" != 0 ] && grep -q '^CONFIG_RADIO_ASSERT_ON_COM_PROBLEM=y' build/.config; then
    echo "CONFIG_RADIO_ASSERT_ON_COM_PROBLEM is still set"; exit 1
fi
symbols=$(strings -a build/cf2.elf)  # not piped into grep -q: with pipefail the early exit would fail the check
grep -qx 'OutOfTree' <<< "$symbols" || { echo "learned controller missing from the binary"; exit 1; }
checkpoint=$(grep -m1 -oE 'char name\[\] = "[^"]*"' external/blob/actor.h | cut -d'"' -f2)
grep -qF "$checkpoint" <<< "$symbols" || { echo "checkpoint $checkpoint missing from the binary"; exit 1; }
history=$(grep -oE 'ACTION_HISTORY_LENGTH = [0-9]+' rl_tools_inference_executor.cpp | grep -oE '[0-9]+$')

grep -E "^(Flash|RAM) " build_cf2.log
echo "checkpoint: $checkpoint (action history $history)"
echo "built $PWD/build/cf2.bin"
echo "flash: cfloader flash $PWD/build/cf2.bin stm32-fw -w radio://0/80/2M/E7E7E7E7E7"
