import "server-only";

import { cache } from "react";

import { fetchMe } from "@/lib/api/auth";

/** Utilisateur connecté. cache() évite de refaire l'appel dans une même page. */
export const getCurrentUser = cache(fetchMe);
