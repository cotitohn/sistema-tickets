import { texts } from "../content/texts";

export function BrandMark({ large = false }: { large?: boolean }) {
  return (
    <img
      src="/brand/logo.png"
      alt={`${texts.brand.name}. ${texts.brand.area}`}
      className={
        large
          ? "h-24 w-auto max-w-full object-contain"
          : "h-16 w-auto max-w-full object-contain"
      }
    />
  );
}
