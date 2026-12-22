import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/errors";
import { getCurrentUser } from "@/lib/auth/current-user";

async function getDisplayName() {
  try {
    const user = await getCurrentUser();
    return user.first_name || user.username;
  } catch (error) {
    // L'en-tête (et la déconnexion) doit rester utilisable si Django est en panne.
    if (error instanceof ApiError) return null;
    throw error;
  }
}

export async function UserMenu() {
  const name = await getDisplayName();
  return (
    <div className="flex items-center gap-4">
      {name && <span className="hidden max-w-48 truncate text-sm sm:inline">{name}</span>}
      <form action="/session/deconnexion" method="post">
        <Button type="submit" size="sm" variant="ghost" className="text-primary-foreground hover:bg-white/15">
          Se déconnecter
        </Button>
      </form>
    </div>
  );
}
