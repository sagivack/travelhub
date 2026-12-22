import type { NextConfig } from "next";

const supabaseUrl = process.env.SUPABASE_URL?.replace(/\/+$/, "");

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  images: {
    // next/image n'accepte que les fichiers publics de notre projet Supabase.
    remotePatterns: supabaseUrl ? [new URL(`${supabaseUrl}/storage/v1/object/public/**`)] : [],
  },
  experimental: {
    // Une image peut peser 4 Mo (Vercel refuse les requêtes de plus de 4,5 Mo).
    serverActions: { bodySizeLimit: "4.5mb" },
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
