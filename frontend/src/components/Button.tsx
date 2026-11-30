import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "ghost" | "danger";

const styles: Record<Variant, string> = {
  primary: "clay-button px-5 py-2.5 font-semibold",
  ghost:
    "clay-control bg-white/10 px-4 py-2 text-sm text-white hover:bg-white/15",
  danger:
    "rounded-full border border-rose-200/30 bg-rose-500/20 px-4 py-2 text-sm text-rose-50",
};

export function Button({
  variant = "primary",
  className = "",
  type = "button",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      type={type}
      className={`${styles[variant]} ${className}`.trim()}
      {...props}
    />
  );
}
