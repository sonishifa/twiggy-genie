/**
 * Draws the cartoon of every dish into public/dishes. Run with `npm run dishes`.
 * The backdrop is larger than the picture, so it fills a frame of any shape.
 */
import { mkdirSync, writeFileSync } from "node:fs";

const FOLDER = new URL("../public/dishes/", import.meta.url);
const INK = "#2f1036";
const LINE = `stroke="${INK}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"`;
const BACKDROPS = {
  lilac: ["#d3b2e8", "#e4cef2"],
  mango: ["#ffcf55", "#ffe08d"],
  pink: ["#f5b3d0", "#fad0e2"],
  sky: ["#aebcf5", "#cbd4fa"],
  mint: ["#a5dccf", "#c6ebe2"],
};

// Shapes

const path = (d, fill) => `<path d="${d}" fill="${fill}" ${LINE}/>`;
const line = (d, color = INK, width = 5) =>
  `<path d="${d}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round" stroke-linejoin="round"/>`;
const oval = (x, y, rx, ry, fill) =>
  `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}" ${LINE}/>`;
const spot = (x, y, rx, fill, ry = rx) =>
  `<ellipse cx="${x}" cy="${y}" rx="${rx}" ry="${ry}" fill="${fill}"/>`;
const box = (x, y, width, height, radius, fill) =>
  `<rect x="${x}" y="${y}" width="${width}" height="${height}" rx="${radius}" fill="${fill}" ${LINE}/>`;
const at = (x, y, shape, { turn = 0, size = 1 } = {}) =>
  `<g transform="translate(${x} ${y}) rotate(${turn}) scale(${size})">${shape}</g>`;
const each = (places, draw) => places.map((place) => draw(...place)).join("");

/** Small marks spread evenly over an oval, the same way every time. */
function scatter(count, [x, y, rx, ry], draw) {
  return Array.from({ length: count }, (_, i) => {
    const angle = i * 2.4;
    const reach = Math.sqrt((i + 0.5) / count);
    return draw(
      (x + Math.cos(angle) * reach * rx).toFixed(1),
      (y + Math.sin(angle) * reach * ry).toFixed(1),
      Math.round((i * 67) % 180),
      i,
    );
  }).join("");
}

// Faces

const MOODS = {
  happy: `<circle cx="-15" r="4.5" fill="${INK}"/><circle cx="15" r="4.5" fill="${INK}"/>${line("M-8 6c4 6 12 6 16 0", INK, 4)}`,
  joyful: `${line("M-21 2c3-6 9-6 12 0M9 2c3-6 9-6 12 0", INK, 4)}<path d="M-8 6h16c0 13-16 13-16 0z" fill="${INK}"/><path d="M-4 13c2-3 6-3 8 0-2 3-6 3-8 0z" fill="#f28aa8"/>`,
  wink: `<circle cx="-15" r="4.5" fill="${INK}"/>${line("M9 1c3-4 9-4 12 0M-8 6c4 6 12 6 16 0", INK, 4)}`,
  yum: `<circle cx="-15" r="4.5" fill="${INK}"/><circle cx="15" r="4.5" fill="${INK}"/><path d="M1 9c0 11 11 11 11-1z" fill="#f2708f"/>${line("M-8 6c4 6 14 6 20 0", INK, 4)}`,
};
const face = (x, y, mood = "happy", size = 1) =>
  at(
    x,
    y,
    `<g fill="#f2708f" opacity=".55"><ellipse cx="-25" cy="9" rx="6" ry="4"/><ellipse cx="25" cy="9" rx="6" ry="4"/></g>${MOODS[mood]}`,
    { size },
  );

// Ingredients

const paneer = (x, y, turn = 0, fill = "#fff3d6") =>
  at(x, y, box(-14, -13, 28, 26, 6, fill) + line("M-6-5h7", "#e8b765", 4), {
    turn,
  });
const leaf = (x, y, turn = 0, size = 1) =>
  at(
    x,
    y,
    path("M-15 0C-8-13 8-13 15 0 8 13-8 13-15 0z", "#5cab4f") +
      line("M-8 0H8", "#2f6b3a", 3),
    { turn, size },
  );
const chilli = (x, y, turn = 0, fill = "#e23b35") =>
  at(
    x,
    y,
    path("M-20-5C-8-9 8-5 21 8 5 14-15 10-20-5z", fill) +
      line("M-20-5l-7-6", "#3f8a3f", 6),
    { turn },
  );
const chickenLeg = (x, y, turn = 0, fill = "#c9702e") =>
  at(
    x,
    y,
    path(
      "M16-6l20-5c2-8 12-6 11 1 7 1 6 11-1 11-2 6-11 5-11-1l-17 6z",
      "#fff6e5",
    ) +
      path("M22 2C16 20-6 27-22 17S-32-14-14-20 24-18 22 2z", fill) +
      line("M-20-4c1-6 5-9 10-10", "#f0a55f", 5),
    { turn },
  );
const mutton = (x, y, turn = 0) =>
  at(
    x,
    y,
    path("M-24-6C-22-20 4-24 18-15S28 16 10 18-26 12-24-6z", "#8a4128") +
      oval(2, -1, 8, 7, "#fff6e5") +
      spot(2, -1, 2.5, "#c98a6a"),
    { turn },
  );
const egg = (x, y, turn = 0) =>
  at(x, y, oval(0, 0, 20, 16, "#fffdf6") + spot(0, 0, 9, "#ffb52e"), { turn });
const lemon = (x, y, turn = 0) =>
  at(
    x,
    y,
    `<circle r="17" fill="#ffd93b" ${LINE}/><circle r="11" fill="#fff3a6"/>${line("M-9 0H9M-5-8L5 8M5-8L-5 8", "#ffd93b", 3)}`,
    { turn },
  );
const onion = (x, y, size = 1) =>
  at(
    x,
    y,
    `<ellipse rx="13" ry="9" fill="none" stroke="${INK}" stroke-width="11"/><ellipse rx="13" ry="9" fill="none" stroke="#dd9fd0" stroke-width="5"/>`,
    { size },
  );
const pepper = (x, y, turn = 0, fill = "#5cab4f") =>
  at(x, y, path("M-14 7C-14-13 14-13 14 7L6 9C6-2-6-2-6 9z", fill), {
    turn,
    size: 1.4,
  });
const tomato = (x, y, turn = 0) =>
  at(
    x,
    y,
    path("M-17-4H17C17 18-17 18-17-4z", "#ee5548") +
      spot(-6, 3, 2.5, "#ffd98a") +
      spot(5, 3, 2.5, "#ffd98a"),
    { turn },
  );
const peanut = (x, y, turn = 0, size = 1) =>
  at(
    x,
    y,
    path(
      "M-13 0c0-9 9-10 13-5 4-5 13-4 13 5s-9 10-13 5C-4 10-13 9-13 0z",
      "#e0a95c",
    ),
    { turn, size },
  );
const cashew = (x, y, turn = 0) =>
  at(
    x,
    y,
    path(
      "M-13-4C-10 12 10 12 13-4 9-9 5-7 4-2 1 2-2 2-4-2-5-7-10-9-13-4z",
      "#f6dca6",
    ),
    { turn, size: 1.4 },
  );
const butter = (x, y, turn = -8) =>
  at(
    x,
    y,
    box(-15, -10, 30, 20, 5, "#ffe46b") + line("M-7-3h8", "#fff7c4", 4),
    { turn },
  );
const prawn = (x, y, turn = 0) =>
  at(
    x,
    y,
    path("M-20 10l-13 2 5-12 13-1z", "#f2684a") +
      path(
        "M-20 11C-30-18 10-32 23-6 28 6 20 14 12 11 14-2 2-8-6 0-9 4-10 9-20 11z",
        "#ff9470",
      ) +
      line("M-10-14l3 11M4-17l-2 11M16-11l-6 8", "#e2553a", 4),
    { turn },
  );
const cream = (x, y) =>
  line(`M${x - 24} ${y}c6-12 38-12 42-2s-26 12-26 3 14-6 14-2`, "#fff6e5", 6);
const springOnions = (area, count = 8) =>
  scatter(
    count,
    area,
    (x, y) =>
      `<circle cx="${x}" cy="${y}" r="4" fill="#dff0b8" stroke="#4f9a45" stroke-width="3"/>`,
  );
const grains = (area, color, count = 34) =>
  scatter(count, area, (x, y, turn) =>
    at(x, y, line("M-4 0h8", color, 3.5), { turn }),
  );

// Dishes to serve in

const RIM = 128;
const bowl = (fill, inside, contents, front = "") =>
  oval(120, RIM, 86, 27, fill) +
  spot(120, RIM + 2, 74, inside, 19) +
  contents +
  path(
    "M34 128C38 186 74 208 120 208s82-22 86-80C196 160 44 160 34 128z",
    fill,
  ) +
  line("M50 160c6 14 16 22 28 28", "#ffffff88", 6) +
  front;
const karahi = (inside, contents) =>
  line("M36 132C12 120 12 156 38 152M204 132c24-12 24 24-2 20", INK, 15) +
  line("M36 132C12 120 12 156 38 152M204 132c24-12 24 24-2 20", "#e2a13c", 6) +
  bowl("#7d7391", inside, contents);
const handi = (contents) =>
  contents +
  path("M54 124h132c26 24 20 84-32 84H86c-52 0-58-60-32-84z", "#c4693d") +
  box(44, 112, 152, 20, 10, "#dd8552") +
  line("M56 158c-2 16 4 28 14 34", "#eea478", 6);
const heap = (fill, top = 52) =>
  path(
    `M48 134C52 ${top + 20} 88 ${top} 120 ${top}S188 ${top + 20} 192 134C170 164 70 164 48 134z`,
    fill,
  );
const plate = (contents, fill = "#ffffff") =>
  oval(120, 178, 100, 30, fill) +
  spot(120, 176, 78, "#0000000f", 20) +
  contents;
const bananaLeaf = (contents) =>
  path("M14 178C48 138 192 138 228 172 196 216 52 218 14 178z", "#6dbb5a") +
  line("M34 178C90 172 150 172 208 174", "#4a9447", 4) +
  contents;
const cup = (x, y, inside, fill = "#ffffff") =>
  path(`M${x - 28} ${y}c2 34 54 34 56 0z`, fill) + oval(x, y, 28, 10, inside);
const takeaway = (contents) =>
  `<g transform="translate(12 6) scale(.9)">${contents}</g>` +
  path("M54 112h132l-14 96H68z", "#fff9f0") +
  path("M54 112h132l-3 20H57z", "#8b3fa0");
const chopsticks =
  line("M150 92L206 26M164 98L222 40", INK, 13) +
  line("M150 92L206 26M164 98L222 40", "#d9954d", 5);

const riceBowl = (fill, rice, grain, toppings) =>
  bowl(fill, rice, heap(rice) + grains([120, 92, 56, 34], grain) + toppings);
const biryani = (toppings) =>
  handi(
    heap("#ffd057", 44) +
      grains([120, 82, 54, 32], "#fff6dc", 24) +
      grains([120, 84, 50, 30], "#ec8a2c", 12) +
      toppings,
  );
const curry = (fill, sauce, contents) => bowl(fill, sauce, contents);
const bun = (x, y, width, filling) => {
  const half = width / 2;
  return (
    path(
      `M${x - half} ${y + 14}h${width}v14c0 16-8 20-20 20h${40 - width}c-12 0-20-4-20-20z`,
      "#f0b563",
    ) +
    filling +
    path(
      `M${x - half} ${y - 10}C${x - half} ${y - 72} ${x + half} ${y - 72} ${x + half} ${y - 10}z`,
      "#f7c77a",
    ) +
    line(`M${x - half + 18} ${y - 34}c6-12 14-17 24-20`, "#ffe3b0", 6)
  );
};

const DISHES = {
  "egg-biryani": [
    "lilac",
    biryani(egg(90, 78, -14) + egg(142, 70, 12) + leaf(118, 100, 20, 0.8)) +
      face(120, 162),
  ],
  "hyderabadi-chicken-biryani": [
    "mango",
    biryani(
      chickenLeg(112, 66, -28) +
        leaf(74, 98, 30, 0.8) +
        leaf(164, 94, -30, 0.8),
    ) + face(120, 162, "joyful"),
  ],
  "mutton-biryani": [
    "pink",
    biryani(mutton(92, 76, -10) + mutton(146, 70, 20) + onion(120, 98, 0.7)) +
      face(120, 162, "yum"),
  ],
  "paneer-biryani": [
    "sky",
    biryani(
      paneer(84, 82, -12) +
        paneer(122, 62, 10) +
        paneer(156, 86, 24) +
        leaf(118, 98, 0, 0.7),
    ) + face(120, 162, "wink"),
  ],
  "veg-dum-biryani": [
    "mint",
    biryani(
      each(
        [
          [84, 84, 0],
          [152, 78, 0],
          [122, 98, 0],
        ],
        (x, y) => oval(x, y, 12, 11, "#f58a35"),
      ) +
        each(
          [
            [110, 66],
            [134, 74],
            [98, 104],
            [150, 102],
          ],
          (x, y) => oval(x, y, 7, 7, "#6dbb5a"),
        ) +
        leaf(122, 48, -20, 0.8),
    ) + face(120, 162),
  ],

  "chilli-paneer": [
    "sky",
    curry(
      "#4a3b78",
      "#b83224",
      paneer(78, 112, -14, "#f29a4a") +
        pepper(112, 100, 10) +
        paneer(142, 106, 16, "#f29a4a") +
        chilli(168, 122, -30) +
        paneer(110, 126, 4, "#f29a4a"),
    ) + face(120, 178, "yum"),
  ],
  "egg-fried-rice": [
    "pink",
    chopsticks +
      riceBowl(
        "#5b7be0",
        "#fff0c9",
        "#e2b86a",
        each(
          [
            [88, 88, 10],
            [138, 78, -20],
            [116, 110, 30],
            [160, 108, 0],
          ],
          (x, y, turn) =>
            at(x, y, box(-12, -8, 24, 16, 7, "#ffc83a"), { turn }),
        ) + springOnions([120, 96, 52, 26]),
      ) +
      face(120, 178),
  ],
  "kung-pao-chicken": [
    "mango",
    takeaway(
      heap("#a8482a", 60) +
        each(
          [
            [82, 92, 0],
            [122, 76, 0],
            [158, 94, 0],
          ],
          (x, y) => oval(x, y, 20, 16, "#cf6f35"),
        ) +
        peanut(102, 102, 20) +
        peanut(142, 104, -30) +
        chilli(118, 54, -20),
    ) + face(120, 166, "yum"),
  ],
  "schezwan-fried-rice": [
    "lilac",
    chopsticks +
      riceBowl(
        "#3f3357",
        "#ef6a3f",
        "#ffd08f",
        chilli(98, 84, 10) +
          pepper(142, 96, -12) +
          springOnions([120, 98, 52, 26]),
      ) +
      face(120, 178, "joyful"),
  ],
  "veg-hakka-noodles": [
    "mint",
    takeaway(
      heap("#f6c65b", 58) +
        line(
          "M66 104c4-30 34-42 46-20s-24 34-28 14 32-46 56-30 8 42-10 34 6-38 30-28 12 30 8 36",
          "#c98a28",
          5,
        ) +
        line("M126 72c10-20 26-34 40-38", INK, 14) +
        line("M126 72c10-20 26-34 40-38", "#f6c65b", 6) +
        chopsticks +
        pepper(88, 84, -20) +
        at(146, 98, box(-14, -4, 28, 8, 4, "#f58a35"), { turn: 20 }),
    ) + face(120, 166, "joyful"),
  ],
  "veg-manchurian": [
    "pink",
    curry(
      "#f6efe4",
      "#7a3420",
      each(
        [
          [78, 112],
          [160, 112],
          [118, 100],
          [98, 130],
          [142, 130],
        ],
        (x, y) =>
          oval(x, y, 22, 20, "#a8552c") +
          line(`M${x - 10} ${y - 6}c2-5 6-7 10-7`, "#dc9159", 4),
      ) + springOnions([120, 112, 60, 20]),
    ) + face(120, 180),
  ],

  "chocolate-brownie": [
    "pink",
    plate(
      path("M58 108l62-24 64 22v56l-62 26-64-26z", "#5b2f22") +
        path("M58 108l62-24 64 22-62 26z", "#8a4b32") +
        path(
          "M58 108l62-24 64 22v18c-8 8-14-2-20 2s-6 20-15 18-5-14-14-10-13-2-20-6-8 12-16 8-6-14-14-12-9-2-7-16z",
          "#3b1b18",
        ) +
        `<circle cx="120" cy="74" r="27" fill="#fff6e5" ${LINE}/>` +
        oval(136, 46, 9, 9, "#e23b52") +
        line("M140 38c2-8 8-12 14-13", INK, 4),
    ) + face(120, 74, "yum", 0.75),
  ],
  "fruit-custard": [
    "sky",
    path("M62 78h116l-12 92c-2 16-90 16-92 0z", "#ffe9a3") +
      path("M106 178h28l6 26h-40z", "#ffffff") +
      oval(120, 208, 42, 9, "#ffffff") +
      oval(120, 78, 62, 20, "#ffdb6e") +
      each(
        [
          [88, 70, "#8b3fa0"],
          [146, 62, "#8b3fa0"],
          [112, 58, "#e23b52"],
          [160, 78, "#e23b52"],
        ],
        (x, y, fill) => oval(x, y, 12, 12, fill),
      ) +
      at(128, 80, path("M-20-6C-10 8 10 8 20-6 12-10-12-10-20-6z", "#b7dd7a")) +
      face(120, 134, "joyful"),
  ],
  "gulab-jamun": [
    "mango",
    bowl(
      "#8b3fa0",
      "#e8a33a",
      oval(76, 106, 30, 28, "#9a4a22") +
        oval(166, 106, 30, 28, "#9a4a22") +
        oval(120, 96, 36, 34, "#b1592a") +
        line("M98 82c4-8 10-12 18-13", "#e39a5c", 6) +
        spot(76, 88, 4, "#8fc46a") +
        spot(168, 88, 4, "#8fc46a"),
    ) +
      face(120, 100, "joyful", 0.9) +
      line("M78 176c12 8 24-8 40 0s28-8 44 0", "#ffc83a", 6),
  ],
  "peanut-chikki": [
    "lilac",
    at(
      120,
      124,
      box(-74, -60, 148, 124, 18, "#c9792d") +
        scatter(16, [0, 0, 60, 46], (x, y, turn) => peanut(x, y, turn, 0.85)) +
        spot(0, 6, 42, "#dc9340", 26),
      { turn: -8 },
    ) + face(120, 126, "wink", 1.1),
  ],
  rasmalai: [
    "pink",
    bowl(
      "#5b7be0",
      "#fff0b8",
      oval(82, 112, 32, 20, "#ffe07a") +
        oval(160, 112, 32, 20, "#ffe07a") +
        oval(120, 122, 34, 21, "#ffe895") +
        each(
          [
            [78, 108],
            [90, 114],
            [156, 106],
            [168, 112],
            [114, 116],
            [128, 122],
          ],
          (x, y) => spot(x, y, 4, "#7bb85a"),
        ) +
        line("M118 108l8 4M160 118l6-2", "#e2742c", 4),
    ) + face(120, 180),
  ],

  "grilled-chicken-bowl": [
    "mint",
    bowl(
      "#ffffff",
      "#8ccf6d",
      leaf(58, 112, -40, 1.4) +
        leaf(184, 110, 40, 1.4) +
        leaf(120, 84, 90, 1.4) +
        each(
          [
            [90, 104, -14],
            [122, 98, 0],
            [154, 104, 14],
          ],
          (x, y, turn) =>
            at(
              x,
              y,
              box(-15, -24, 30, 48, 14, "#e0a05a") +
                line("M-8-10L8-4M-8 4l16 6", "#7a3d1f", 5),
              { turn },
            ),
        ) +
        tomato(70, 128) +
        tomato(170, 130),
    ) + face(120, 180, "wink"),
  ],
  "millet-khichdi": [
    "lilac",
    bowl(
      "#dd8552",
      "#f4cf62",
      path(
        "M44 132c10-34 40-44 76-44s66 10 76 44C176 164 64 164 44 132z",
        "#f4cf62",
      ) +
        grains([120, 112, 58, 16], "#c9962f", 26) +
        butter(120, 94) +
        leaf(78, 114, -20, 0.7) +
        leaf(162, 114, 20, 0.7),
    ) + face(120, 180),
  ],
  "paneer-tikka-salad": [
    "mango",
    bowl(
      "#8b3fa0",
      "#8ccf6d",
      each(
        [
          [54, 114, -50],
          [88, 98, -80],
          [152, 98, 80],
          [186, 114, 50],
        ],
        (x, y, turn) => leaf(x, y, turn, 1.5),
      ) +
        tomato(76, 124) +
        onion(166, 124) +
        at(
          120,
          88,
          line("M-78 0H78", INK, 11) +
            line("M-78 0H78", "#d9b07a", 4) +
            paneer(-46, 0, 0, "#f29a4a") +
            pepper(-16, 0, 90) +
            paneer(14, 0, 0, "#f29a4a") +
            pepper(46, 0, 90, "#e23b35"),
          { turn: -14 },
        ),
    ) + face(120, 180, "joyful"),
  ],
  "quinoa-salad": [
    "pink",
    bowl(
      "#62b8aa",
      "#f3ddb0",
      heap("#f3ddb0", 66) +
        scatter(
          34,
          [120, 100, 56, 28],
          (x, y) =>
            `<circle cx="${x}" cy="${y}" r="3.5" fill="none" stroke="#c9995a" stroke-width="2.5"/>`,
        ) +
        each(
          [
            [86, 96],
            [150, 90],
          ],
          (x, y) => oval(x, y, 17, 14, "#b9e08a") + spot(x, y, 7, "#e6f6c8"),
        ) +
        tomato(120, 78) +
        tomato(164, 118) +
        leaf(112, 112, 20, 0.8),
    ) + face(120, 180),
  ],
  "sprouts-chaat": [
    "sky",
    bowl(
      "#ffc83a",
      "#d8b56a",
      heap("#c9a35a", 70) +
        scatter(15, [120, 102, 58, 26], (x, y, turn) =>
          at(
            x,
            y,
            line("M4 0c10-2 12-10 8-14", INK, 9) +
              line("M4 0c10-2 12-10 8-14", "#fffbea", 4) +
              oval(0, 0, 9, 7, "#8fbf55"),
            { turn },
          ),
        ) +
        lemon(158, 84) +
        onion(86, 86, 0.8),
    ) + face(120, 180, "yum"),
  ],

  "aloo-paratha": [
    "mint",
    plate(
      oval(120, 156, 84, 30, "#dda04c") +
        oval(120, 146, 84, 30, "#e9b565") +
        `<circle cx="120" cy="112" r="68" fill="#f4c878" ${LINE}/>` +
        each(
          [
            [84, 84, 9],
            [152, 78, 7],
            [168, 120, 10],
            [78, 134, 8],
            [120, 158, 9],
            [112, 64, 6],
          ],
          (x, y, size) => spot(x, y, size, "#c98238", size * 0.8),
        ) +
        butter(140, 92, 10),
    ) + face(116, 122, "joyful", 1.1),
  ],
  "butter-chicken": [
    "lilac",
    karahi(
      "#f0803a",
      chickenLeg(94, 104, -14, "#dd6a2c") +
        chickenLeg(146, 116, 18, "#dd6a2c") +
        cream(106, 134) +
        leaf(120, 84, 10, 0.8),
    ) + face(120, 178, "yum"),
  ],
  "chole-bhature": [
    "pink",
    plate(
      path("M20 146C14 70 142 44 158 118 164 164 34 186 20 146z", "#f4c878") +
        line("M42 100c10-18 26-26 44-28", "#ffe6b3", 7) +
        spot(122, 90, 7, "#d99645") +
        spot(48, 144, 6, "#d99645") +
        cup(176, 156, "#8a4a26", "#ffc83a") +
        each(
          [
            [164, 152],
            [178, 150],
            [190, 156],
            [174, 160],
          ],
          (x, y) =>
            `<circle cx="${x}" cy="${y}" r="7" fill="#d9a04e" stroke="${INK}" stroke-width="3"/>`,
        ) +
        chilli(194, 122, 60, "#5cab4f"),
    ) + face(90, 128, "joyful", 1.1),
  ],
  "dal-makhani": [
    "mango",
    curry(
      "#d9824a",
      "#6b2f22",
      each(
        [
          [72, 124],
          [94, 114],
          [162, 130],
          [174, 118],
          [148, 112],
        ],
        (x, y) => spot(x, y, 6, "#a35a3c", 4),
      ) +
        cream(116, 130) +
        butter(136, 112),
    ) + face(120, 180),
  ],
  "jeera-rice": [
    "sky",
    riceBowl(
      "#8b3fa0",
      "#fffaf0",
      "#d9cfe0",
      grains([120, 92, 54, 32], "#8a5a2b", 14) + leaf(120, 56, -14, 0.9),
    ) + face(120, 180, "wink"),
  ],
  "kadai-paneer": [
    "mango",
    karahi(
      "#cf4a2a",
      paneer(76, 116, -14) +
        pepper(104, 100, -10) +
        paneer(134, 104, 12) +
        pepper(166, 114, 20, "#ffc83a") +
        paneer(108, 130, 4) +
        tomato(148, 132),
    ) + face(120, 178, "joyful"),
  ],
  "paneer-butter-masala": [
    "pink",
    curry(
      "#5b7be0",
      "#f5903d",
      paneer(80, 112, -12) +
        paneer(122, 102, 8) +
        paneer(162, 114, 20) +
        cream(112, 134) +
        leaf(146, 90, -30, 0.7),
    ) + face(120, 180),
  ],
  "rogan-josh": [
    "sky",
    curry(
      "#e2a13c",
      "#a32a22",
      mutton(86, 108, -8) +
        mutton(146, 104, 14) +
        mutton(116, 124, 0) +
        leaf(172, 124, 30, 0.7),
    ) + face(120, 180, "yum"),
  ],

  "crab-masala": [
    "sky",
    plate(
      spot(120, 172, 70, "#d9632e", 16) +
        line(
          "M64 136l-30 8M66 152l-26 18M176 136l30 8M174 152l26 18",
          INK,
          14,
        ) +
        line(
          "M64 136l-30 8M66 152l-26 18M176 136l30 8M174 152l26 18",
          "#f0593c",
          5,
        ) +
        line("M72 116C46 110 40 92 48 78M168 116c26-6 32-24 24-38", INK, 16) +
        line(
          "M72 116C46 110 40 92 48 78M168 116c26-6 32-24 24-38",
          "#f0593c",
          6,
        ) +
        at(
          48,
          66,
          path("M-4 18C-24 8-18-20 4-20L0-4 16-12C22 6 8 20-4 18z", "#f0593c"),
        ) +
        at(
          192,
          66,
          `<g transform="scale(-1 1)">${path("M-4 18C-24 8-18-20 4-20L0-4 16-12C22 6 8 20-4 18z", "#f0593c")}</g>`,
        ) +
        path("M54 138C54 84 186 84 186 138 180 180 60 180 54 138z", "#fb7352") +
        line("M76 118c8-10 18-14 28-15", "#ffb59f", 6),
    ) + face(120, 134, "joyful", 1.2),
  ],
  "fish-fry": [
    "mint",
    plate(
      leaf(54, 172, 20, 1.2) +
        path("M166 124l44-34c8 24 8 46 0 70z", "#dd8a35") +
        path("M26 128C46 78 134 72 178 124 136 178 48 178 26 128z", "#f0a848") +
        path("M92 86c10-22 34-22 48-6l-6 14z", "#dd8a35") +
        line("M112 112c8 10 8 22 0 32M136 112c8 8 8 20 0 28", "#b8661f", 5) +
        lemon(182, 178),
    ) + face(72, 126, "happy", 0.95),
  ],
  "prawn-curry": [
    "lilac",
    curry(
      "#62b8aa",
      "#f2a045",
      prawn(82, 108, -6) +
        prawn(144, 102, 14) +
        prawn(118, 130, 4) +
        leaf(176, 122, 40, 0.7) +
        leaf(56, 126, -30, 0.6),
    ) + face(120, 182, "joyful"),
  ],
  "veg-thali": [
    "lilac",
    `<circle cx="120" cy="124" r="96" fill="#e6e4f0" ${LINE}/><circle cx="120" cy="124" r="82" fill="#f7f6fb"/>` +
      each(
        [
          [78, 78, "#f0803a"],
          [124, 62, "#ffd057"],
          [168, 82, "#6dbb5a"],
          [182, 128, "#8a4a26"],
        ],
        (x, y, fill) =>
          `<circle cx="${x}" cy="${y}" r="22" fill="#d5d2e4" ${LINE}/><circle cx="${x}" cy="${y}" r="14" fill="${fill}"/>`,
      ) +
      `<circle cx="78" cy="140" r="34" fill="#f4c878" ${LINE}/>` +
      spot(66, 126, 5, "#c98238") +
      spot(94, 156, 5, "#c98238") +
      path("M112 176c-4-40 60-44 62-4-4 22-58 24-62 4z", "#fffaf0") +
      grains([143, 164, 22, 12], "#d9cfe0", 12) +
      face(78, 142, "wink", 0.7) +
      face(143, 164, "happy", 0.7),
  ],

  "chettinad-chicken": [
    "pink",
    curry(
      "#a34f30",
      "#5e2a1c",
      chickenLeg(96, 106, -16, "#8f4a26") +
        chickenLeg(148, 118, 16, "#8f4a26") +
        leaf(68, 128, 20, 0.8) +
        leaf(120, 88, -20, 0.8) +
        chilli(112, 136, 0),
    ) + face(120, 180, "yum"),
  ],
  "idli-sambar": [
    "mango",
    bananaLeaf(
      oval(76, 146, 46, 25, "#fffdf6") +
        oval(124, 130, 0, 0, "#fff") +
        path("M44 118c0-34 94-34 94 0s-94 34-94 0z", "#fffdf6") +
        line("M62 106c8-8 18-11 28-12", "#e8e0ee", 6) +
        cup(180, 148, "#e2742c", "#8b3fa0") +
        spot(172, 146, 4, "#6dbb5a") +
        spot(188, 149, 4, "#ffd057"),
    ) + face(91, 118, "joyful", 1.05),
  ],
  "lemon-rice": [
    "mint",
    riceBowl(
      "#ffffff",
      "#ffe14d",
      "#fff9cf",
      lemon(152, 76, 10) +
        peanut(92, 82, -20) +
        peanut(118, 108, 20) +
        leaf(108, 62, -20, 0.8) +
        leaf(168, 112, 30, 0.7),
    ) + face(120, 180),
  ],
  "masala-dosa": [
    "lilac",
    bananaLeaf(
      path(
        "M16 140C10 116 24 102 44 102L206 84c22 0 24 46 2 52L46 168c-18 2-28-10-30-28z",
        "#e9a748",
      ) +
        oval(34, 136, 15, 30, "#f7cf85") +
        spot(34, 138, 7, "#ffd93b", 18) +
        line("M70 108l100-11", "#f9d696", 6) +
        cup(92, 180, "#fffaf0", "#8b3fa0") +
        cup(158, 176, "#e2562c", "#ffc83a"),
    ) + face(128, 122, "happy", 1.1),
  ],
  "medu-vada": [
    "sky",
    plate(
      oval(74, 152, 44, 28, "#c9772e") +
        oval(74, 146, 13, 8, "#7a3d1f") +
        oval(166, 152, 44, 28, "#c9772e") +
        oval(166, 146, 13, 8, "#7a3d1f") +
        `<circle cx="120" cy="98" r="56" fill="#dd9140" ${LINE}/><circle cx="120" cy="80" r="15" fill="#aebcf5" ${LINE}/>` +
        line("M80 86c4-10 10-17 18-21", "#f5bf7c", 7),
    ) + face(120, 120, "joyful"),
  ],
  "mysore-masala-dosa": [
    "pink",
    bananaLeaf(
      path(
        "M34 166L126 44c8-10 18-6 22 4l44 112c4 12-4 18-16 18H48c-16 0-22-4-14-12z",
        "#e9a748",
      ) +
        path(
          "M34 166L126 44c8-10 18-6 22 4l2 6L68 178H48c-16 0-22-4-14-12z",
          "#d9482c",
        ) +
        path("M52 176L140 48l8 0 44 112c4 12-4 18-16 18z", "#f0b558") +
        line("M138 76l-32 46", "#fbdc9f", 6) +
        cup(196, 178, "#fffaf0", "#8b3fa0"),
    ) + face(134, 140, "wink", 1.05),
  ],
  "rava-upma": [
    "lilac",
    plate(
      path(
        "M44 172C46 104 84 80 120 80s74 24 76 92c-30 16-122 16-152 0z",
        "#fbe6b4",
      ) +
        scatter(30, [120, 124, 60, 34], (x, y) => spot(x, y, 3, "#dcb468")) +
        cashew(92, 98, -20) +
        cashew(150, 104, 24) +
        leaf(122, 88, 10, 0.9) +
        each(
          [
            [74, 136],
            [164, 140],
            [118, 112],
          ],
          (x, y) => oval(x, y, 7, 7, "#6dbb5a"),
        ),
      "#8b3fa0",
    ) + face(120, 146, "happy", 1.1),
  ],

  "bhel-puri": [
    "mango",
    at(12, 0, heap("#f1cf8b", 34), { size: 0.9 }) +
      scatter(26, [120, 80, 56, 36], (x, y, turn, i) =>
        at(
          x,
          y,
          `<ellipse rx="8" ry="5" fill="${["#fff6dc", "#ffd057", "#fff6dc", "#ee5548", "#6dbb5a"][i % 5]}" stroke="${INK}" stroke-width="2.5"/>`,
          { turn },
        ),
      ) +
      path("M42 108l156 0-62 106c-6 10-26 10-32 0z", "#fffaf0") +
      line("M66 124h28M146 124h28M80 146h14M146 146h14", "#cdbcd6", 5) +
      face(120, 142, "yum", 1.05),
  ],
  "chicken-kathi-roll": [
    "sky",
    at(
      120,
      122,
      path("M-34-48C-34-74 34-74 34-48V40h-68z", "#f0b558") +
        oval(0, -56, 32, 16, "#fbdc9f") +
        oval(-10, -58, 11, 8, "#c9702e") +
        oval(9, -54, 11, 8, "#c9702e") +
        spot(0, -64, 4, "#6dbb5a") +
        spot(-2, -48, 4, "#dd9fd0") +
        path("M-40-18L40-34V74c0 14-80 14-80 0z", "#fffaf0") +
        path("M-40 34L40 18v18L-40 52z", "#8b3fa0"),
      { turn: 14 },
    ) + at(120, 122, face(0, 0, "joyful"), { turn: 14 }),
  ],
  dabeli: [
    "mint",
    plate(
      bun(
        120,
        128,
        156,
        path("M40 124c10-16 150-16 160 0l-6 22H46z", "#a34a28") +
          scatter(
            14,
            [120, 128, 70, 8],
            (x, y, turn, i) =>
              `<circle cx="${x}" cy="${y}" r="6.5" fill="${i % 3 ? "#d92b56" : "#ffd057"}" stroke="${INK}" stroke-width="3"/>`,
          ) +
          peanut(74, 126, 10, 0.8) +
          peanut(164, 126, -10, 0.8),
      ),
    ) + face(120, 98, "joyful", 1.05),
  ],
  "pani-puri": [
    "pink",
    plate(
      `<circle cx="62" cy="142" r="36" fill="#e2a04a" ${LINE}/><circle cx="142" cy="150" r="34" fill="#e2a04a" ${LINE}/><circle cx="102" cy="108" r="48" fill="#f0b558" ${LINE}/>` +
        oval(104, 72, 19, 9, "#7a4a1f") +
        spot(102, 71, 9, "#8fbf55", 4) +
        line("M66 98c4-10 9-16 16-20", "#fbdc9f", 6) +
        path("M166 84h50l-6 88c-1 10-37 10-38 0z", "#e8f6d4") +
        path("M169 108h44l-4 64c-1 10-35 10-36 0z", "#8fbf55") +
        leaf(190, 84, -30, 0.9),
    ) + face(102, 116, "yum"),
  ],
  "pav-bhaji": [
    "lilac",
    plate(
      path("M118 128c0-44 96-44 96 0v28c0 14-96 14-96 0z", "#f7c77a") +
        line("M132 112c4-6 9-9 15-10", "#ffe3b0", 5) +
        path("M18 142c4 54 112 54 116 0z", "#8b3fa0") +
        oval(76, 142, 58, 20, "#e0542c") +
        butter(76, 134) +
        leaf(48, 142, 20, 0.6) +
        leaf(106, 144, -20, 0.6),
    ) + face(168, 134, "joyful", 0.95),
  ],
  "vada-pav": [
    "mango",
    plate(
      bun(
        120,
        130,
        150,
        path("M50 128c4-38 136-38 140 0-4 24-136 24-140 0z", "#dd9140") +
          path(
            "M44 128c12-8 20 8 34 0s22 8 40 0 24 8 42 0 24 6 36 0l-2 16H46z",
            "#6dbb5a",
          ),
      ),
    ) +
      chilli(196, 172, -20, "#5cab4f") +
      face(120, 98, "wink", 1.05),
  ],
};

mkdirSync(FOLDER, { recursive: true });
for (const [slug, [backdrop, drawing]] of Object.entries(DISHES)) {
  const [color, light] = BACKDROPS[backdrop];
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240"><path fill="${color}" d="M-960-960h2160v2160H-960z"/><circle cx="120" cy="124" r="108" fill="${light}"/><ellipse cx="120" cy="210" rx="84" ry="10" fill="${INK}" opacity=".15"/>${drawing}</svg>\n`;
  writeFileSync(new URL(`${slug}.svg`, FOLDER), svg);
}
console.log(`Drew ${Object.keys(DISHES).length} dishes`);
