import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  transpilePackages: [
    "@techlit/config",
    "@techlit/contracts",
    "@techlit/prompt-compiler",
    "@techlit/ui"
  ]
};

export default nextConfig;
