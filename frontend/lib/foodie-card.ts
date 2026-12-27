import { dishArt } from "./dish-art";

const WIDTH = 1080;
const HEIGHT = 1350;

export type FoodieCardText = {
  /** "Asha is a Dosa Dost", in two parts. */
  name: string;
  title: string;
  /** Favourite dishes, most ordered first. */
  dishes: string[];
  tried: number;
};

/** Draws the card as a picture, so what is seen is exactly what is shared. */
export async function drawFoodieCard(card: FoodieCardText): Promise<Blob> {
  const canvas = document.createElement("canvas");
  canvas.width = WIDTH;
  canvas.height = HEIGHT;
  const context = canvas.getContext("2d")!;
  const style = getComputedStyle(document.documentElement);
  const color = (name: string) => style.getPropertyValue(`--color-${name}`);
  const heading = style.getPropertyValue("--font-heading");
  // Only the font itself: its fallback is Arial, which Android and Linux lack.
  await document.fonts.load(`800 64px ${heading.split(",")[0]}`);

  const sky = context.createLinearGradient(0, 0, 0, HEIGHT);
  sky.addColorStop(0, color("jamun"));
  sky.addColorStop(1, color("dusk"));
  context.fillStyle = sky;
  context.fillRect(0, 0, WIDTH, HEIGHT);

  const write = (text: string, y: number, size: number, fill: string) => {
    context.textAlign = "center";
    context.fillStyle = color(fill);
    context.font = `800 ${size}px ${heading}`;
    context.fillText(text, WIDTH / 2, y, WIDTH - 120);
  };
  write(`${card.name} is a`, 150, 64, "card");
  write(card.title, 270, 130, "mango");

  const [favourite, ...others] = await Promise.all(
    card.dishes.slice(0, 3).map((dish) => loadDrawing(dishArt(dish))),
  );
  const middle = 620;
  if (others[0]) drawInCircle(context, others[0], 190, middle + 170, 130);
  if (others[1])
    drawInCircle(context, others[1], WIDTH - 190, middle + 170, 130);
  drawInCircle(context, favourite, WIDTH / 2, middle, 280);

  write(`Favourite: ${card.dishes[0]}`, 1040, 58, "card");
  const dishes = card.tried === 1 ? "1 dish" : `${card.tried} dishes`;
  write(`${dishes} tried so far`, 1120, 50, "blush");
  write("twiggy genie", 1250, 56, "mango");
  write(window.location.host, 1305, 34, "card");

  return new Promise((resolve, reject) =>
    canvas.toBlob((blob) =>
      blob ? resolve(blob) : reject(new Error("The card could not be drawn")),
    ),
  );
}

/** Some browsers only draw an SVG on a canvas when it states its own size. */
async function loadDrawing(path: string): Promise<HTMLImageElement> {
  const svg = await (await fetch(path)).text();
  const sized = svg.replace("<svg ", '<svg width="600" height="600" ');
  const image = new Image();
  image.src = `data:image/svg+xml,${encodeURIComponent(sized)}`;
  await image.decode();
  return image;
}

function drawInCircle(
  context: CanvasRenderingContext2D,
  image: HTMLImageElement,
  x: number,
  y: number,
  radius: number,
) {
  context.save();
  context.beginPath();
  context.arc(x, y, radius, 0, 2 * Math.PI);
  context.lineWidth = 24;
  context.strokeStyle = "white";
  context.stroke();
  context.clip();
  context.drawImage(image, x - radius, y - radius, radius * 2, radius * 2);
  context.restore();
}
