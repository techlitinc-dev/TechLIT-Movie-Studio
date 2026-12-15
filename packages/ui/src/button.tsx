import type { ButtonHTMLAttributes, ReactNode } from "react";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  children: ReactNode;
}

export function Button({ variant = "secondary", children, type = "button", ...props }: ButtonProps) {
  const className = [
    "techlit-button",
    variant === "primary" ? "techlit-button--primary" : undefined,
    variant === "ghost" ? "techlit-button--ghost" : undefined,
    variant === "danger" ? "techlit-button--danger" : undefined,
    props.className
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <button {...props} className={className} type={type}>
      {children}
    </button>
  );
}
