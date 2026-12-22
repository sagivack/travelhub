"use client";

import { useActionState } from "react";

import { SubmitButton } from "@/components/submit-button";
import { Alert } from "@/components/ui/alert";
import {
  AlertDialog,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import type { FormState } from "@/lib/validation/form-state";

interface ConfirmDeleteProps {
  /** Server Action déjà liée à l'élément, par exemple removeTrip.bind(null, id). */
  action: () => Promise<FormState>;
  title: string;
  /** Ce que la personne va perdre. */
  description: string;
  confirmText: string;
  triggerText?: string;
  /** Nom complet du bouton pour les lecteurs d'écran quand plusieurs boutons se ressemblent. */
  triggerLabel?: string;
  size?: "default" | "sm";
}

/** Bouton de suppression avec confirmation, commun à tous les types de données. */
export function ConfirmDelete({
  action,
  title,
  description,
  confirmText,
  triggerText = "Supprimer",
  triggerLabel,
  size = "default",
}: ConfirmDeleteProps) {
  const [state, submit] = useActionState(action, {});

  return (
    <AlertDialog>
      <AlertDialogTrigger asChild>
        <Button
          variant={size === "sm" ? "ghost" : "outline"}
          size={size}
          className="text-destructive"
          aria-label={triggerLabel}
        >
          {triggerText}
        </Button>
      </AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogTitle>{title}</AlertDialogTitle>
        <AlertDialogDescription>{description}</AlertDialogDescription>
        {state.message && <Alert variant="destructive">{state.message}</Alert>}
        <form action={submit} className="flex flex-wrap justify-end gap-3">
          <AlertDialogCancel asChild>
            <Button variant="outline">Annuler</Button>
          </AlertDialogCancel>
          <SubmitButton variant="destructive" pendingText="Un instant…">
            {confirmText}
          </SubmitButton>
        </form>
      </AlertDialogContent>
    </AlertDialog>
  );
}
