// Turns any controller into one fixed layout, so the rest of the code
// never has to care which controller it is.

const BUTTONS = ["A", "B", "X", "Y", "L1", "R1", "L2", "R2", "Select", "Start",
                 "L3", "R3", "Up", "Down", "Left", "Right"];
const STICKS = ["LX", "LY", "RX", "RY"]; // right and down are positive

const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

const loadMap = (pad) => {
  try { return JSON.parse(localStorage.getItem("pad:" + pad.id)); } catch { return null; }
};
const saveMap = (pad, map) => {
  try { localStorage.setItem("pad:" + pad.id, JSON.stringify(map)); return true; } catch { return false; }
};

// A map says where each control lives, for example:
//   A:  { button: 0 }
//   L2: { axis: 4, rest: -1, full: 1 }
// "rest" is the value when untouched, "full" when pushed all the way.
function amount(pad, where) {
  if (!where) return 0;
  if ("button" in where) return pad.buttons[where.button]?.value ?? 0;
  return ((pad.axes[where.axis] ?? where.rest) - where.rest) / (where.full - where.rest);
}

// Returns { buttons: {A: 0..1, ...}, sticks: {LX: -1..1, ...} }, or null
// if this controller hasn't been set up yet.
function readPad(pad, map) {
  const buttons = {}, sticks = {};
  if (pad.mapping === "standard") {
    BUTTONS.forEach((name, i) => (buttons[name] = pad.buttons[i]?.value ?? 0));
    STICKS.forEach((name, i) => (sticks[name] = pad.axes[i] ?? 0));
    return { buttons, sticks };
  }
  if (!map) return null;
  for (const name of BUTTONS) buttons[name] = clamp(amount(pad, map[name]), 0, 1);
  for (const name of STICKS) sticks[name] = clamp(amount(pad, map[name]), -1, 1);

  // Some controllers squeeze the whole D-pad into one axis with 8 positions:
  // -1 is up, then clockwise in steps of 2/7.
  if (map.Up && "axis" in map.Up && map.Up.axis === map.Right?.axis) {
    const position = Math.round((pad.axes[map.Up.axis] + 1) * 3.5);
    buttons.Up = +[7, 0, 1].includes(position);
    buttons.Right = +[1, 2, 3].includes(position);
    buttons.Down = +[3, 4, 5].includes(position);
    buttons.Left = +[5, 6, 7].includes(position);
  }
  return { buttons, sticks };
}
