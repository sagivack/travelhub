import Link from "next/link";

import { MessagePage } from "@/components/layout/message-page";
import { Button } from "@/components/ui/button";

export default function NotFound() {
  return (
    <MessagePage title="Cette page n'existe pas">
      <p>L&apos;adresse est peut-être incomplète, ou la page a été déplacée.</p>
      <Button asChild>
        <Link href="/">Retour à l&apos;accueil</Link>
      </Button>
    </MessagePage>
  );
}
