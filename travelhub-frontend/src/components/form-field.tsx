import { useId } from "react";

import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { NativeSelect } from "@/components/ui/native-select";
import { Textarea } from "@/components/ui/textarea";

interface FieldInfo {
  name: string;
  label: string;
  hint?: string;
  errors?: string[];
}

interface ControlProps {
  id: string;
  name: string;
  "aria-invalid": boolean;
  "aria-describedby": string | undefined;
}

/**
 * Étiquette, aide et erreurs communes à tous les champs, reliées pour les lecteurs d'écran.
 * useId évite les doublons : Next.js garde dans le document les pages déjà visitées.
 */
function Field({ name, label, hint, errors, children }: FieldInfo & { children: (props: ControlProps) => React.ReactNode }) {
  const id = useId();
  const hasError = Boolean(errors?.length);
  const helpId = `${id}-aide`;
  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      {children({
        id,
        name,
        "aria-invalid": hasError,
        "aria-describedby": hasError || hint ? helpId : undefined,
      })}
      {hasError ? (
        <p id={helpId} className="text-sm text-destructive">
          {errors!.join(" ")}
        </p>
      ) : hint ? (
        <p id={helpId} className="text-sm text-muted-foreground">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function FormField({ name, label, hint, errors, ...props }: FieldInfo & React.ComponentProps<"input">) {
  return (
    <Field name={name} label={label} hint={hint} errors={errors}>
      {(control) => <Input {...control} {...props} />}
    </Field>
  );
}

export function TextareaField({ name, label, hint, errors, ...props }: FieldInfo & React.ComponentProps<"textarea">) {
  return (
    <Field name={name} label={label} hint={hint} errors={errors}>
      {(control) => <Textarea {...control} {...props} />}
    </Field>
  );
}

export function SelectField({
  name,
  label,
  hint,
  errors,
  options,
  defaultValue,
  ...props
}: FieldInfo & React.ComponentProps<"select"> & { options: Record<string, string> }) {
  return (
    <Field name={name} label={label} hint={hint} errors={errors}>
      {(control) => (
        // key : après un envoi, React remet un <select> à sa première valeur ; on le recrée.
        <NativeSelect key={String(defaultValue)} defaultValue={defaultValue} {...control} {...props}>
          {Object.entries(options).map(([value, text]) => (
            <option key={value} value={value}>
              {text}
            </option>
          ))}
        </NativeSelect>
      )}
    </Field>
  );
}
