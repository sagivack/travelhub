import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, test, vi } from "vitest";

import { ConfirmDelete } from "@/components/confirm-delete";

test("demande confirmation avant de supprimer, puis affiche un refus éventuel", async () => {
  const action = vi.fn().mockResolvedValue({ message: "Vous n'avez pas la permission." });
  render(
    <ConfirmDelete action={action} title="Supprimer « Japon » ?" description="Définitif." confirmText="Oui, supprimer" />,
  );

  await userEvent.click(screen.getByRole("button", { name: "Supprimer" }));
  expect(screen.getByRole("alertdialog")).toHaveTextContent("Japon");
  expect(action).not.toHaveBeenCalled();

  await userEvent.click(screen.getByRole("button", { name: "Oui, supprimer" }));
  expect(action).toHaveBeenCalledOnce();
  expect(await screen.findByRole("alert")).toHaveTextContent("permission");
});
