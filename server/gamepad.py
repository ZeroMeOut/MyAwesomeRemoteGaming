import time
import vgamepad as vg

pad = None

button_map = {
    "A": vg.XUSB_BUTTON.XUSB_GAMEPAD_A,
    "B": vg.XUSB_BUTTON.XUSB_GAMEPAD_B,
    "X": vg.XUSB_BUTTON.XUSB_GAMEPAD_X,
    "Y": vg.XUSB_BUTTON.XUSB_GAMEPAD_Y,

    "L1": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_SHOULDER,
    "R1": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_SHOULDER,
    "L3": vg.XUSB_BUTTON.XUSB_GAMEPAD_LEFT_THUMB,
    "R3": vg.XUSB_BUTTON.XUSB_GAMEPAD_RIGHT_THUMB,

    "Start": vg.XUSB_BUTTON.XUSB_GAMEPAD_START,
    "Select": vg.XUSB_BUTTON.XUSB_GAMEPAD_BACK,

    "Up": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_UP,
    "Down": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_DOWN,
    "Left": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_LEFT,
    "Right": vg.XUSB_BUTTON.XUSB_GAMEPAD_DPAD_RIGHT,
}

def init_gamepad():
    global pad
    if pad is None:
        pad = vg.VX360Gamepad()

def limit(value, low, high):
    """Never trust the network: keep the value in range."""
    return max(low, min(high, float(value)))

def apply(state):
    buttons = state.get("buttons", {})
    sticks = state.get("sticks", {})

    pad.reset()
    for name, code in button_map.items():
        if buttons.get(name, 0) > 0.5:
            pad.press_button(button=code)

    pad.left_joystick_float(limit(sticks.get("LX", 0), -1, 1), -limit(sticks.get("LY", 0), -1, 1))
    pad.right_joystick_float(limit(sticks.get("RX", 0), -1, 1), -limit(sticks.get("RY", 0), -1, 1))

    pad.left_trigger_float(limit(buttons.get("L2", 0), 0, 1))
    pad.right_trigger_float(limit(buttons.get("R2", 0), 0, 1))

    pad.update()

def release():
    if pad is not None:
        pad.reset()
        pad.update()


if __name__ == "__main__":
    init_gamepad()
    names = [*button_map, "L2", "R2"]
    state = {"buttons": {n: 0 for n in names},
             "sticks": {"LX": 0, "LY": -1, "RX": 0, "RY": 0}}
    state["buttons"]["A"] = 1
    apply(state)
    time.sleep(20)
    release()
