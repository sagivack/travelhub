import Link from "next/link";

import { SubmitButton } from "@/components/submit-button";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";

interface FormLayoutProps {
  action: (formData: FormData) => void;
  message?: string;
  submitText: string;
  cancelHref: string;
  children: React.ReactNode;
}

/** Cadre commun aux formulaires de création et de modification. */
export function FormLayout({ action, message, submitText, cancelHref, children }: FormLayoutProps) {
  return (
    <form action={action} noValidate className="max-w-2xl space-y-6">
      {message && <Alert variant="destructive">{message}</Alert>}
      {children}
      <div className="flex flex-wrap gap-3">
        <SubmitButton pendingText="Enregistrement…">{submitText}</SubmitButton>
        <Button asChild variant="outline">
          <Link href={cancelHref}>Annuler</Link>
        </Button>
      </div>
    </form>
  );
}
