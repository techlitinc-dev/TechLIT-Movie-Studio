import type { ButtonHTMLAttributes, ReactNode } from "react";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary";
  children: ReactNode;
}

export function Button({ variant = "secondary", children, type = "button", ...props }: ButtonProps) {
  const className = [
    "techlit-button",
    variant === "primary" ? "techlit-button--primary" : undefined,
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
