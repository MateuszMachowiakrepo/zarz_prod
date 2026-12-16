import { expect, test } from "@playwright/test";

test("rejestracja → budżet → wydatek → wykres", async ({ page, isMobile }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "Załóż darmowe konto" }).click();
  await page.getByLabel("Imię").fill("Ala");
  await page.getByLabel("E-mail").fill(`ala-${Date.now()}-${Math.random()}@example.com`);
  await page.getByLabel("Hasło").fill("bezpieczne-haslo");
  await page.getByRole("button", { name: "Załóż konto" }).click();

  // Kreator budżetu: pilnuje sumy 100% i zapisuje podział.
  await expect(page.getByRole("heading", { name: "Budżet", exact: true })).toBeVisible();
  await page.getByLabel("1. Miesięczny przychód (zł)").fill("2000");
  const save = page.getByRole("button", { name: "Zapisz budżet" });
  await page.getByLabel("Rozrywka", { exact: true }).fill("20");
  await expect(page.getByText("Suma podziału nie może przekroczyć 100%.")).toBeVisible();
  await expect(save).toBeDisabled();
  await page.getByLabel("Rozrywka", { exact: true }).fill("10");
  await save.click();
  await page.getByRole("link", { name: "Przejdź do dashboardu" }).click();

  // Dodanie wydatku od razu zmienia wykres i status kategorii.
  await page.getByRole("button", { name: isMobile ? "Wydatek" : "Dodaj wydatek", exact: true }).click();
  await page.getByLabel("Kwota (zł)").fill("236,50");
  await page.getByRole("dialog").getByText("Rozrywka").click();
  await page.getByLabel("Opis (opcjonalnie)").fill("Koncert");
  await page.getByRole("dialog").getByRole("button", { name: "Dodaj wydatek" }).click();

  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(page.getByText(/1\s763,50\szł/)).toBeVisible();
  const row = page.getByRole("row").filter({ hasText: "Rozrywka" });
  await expect(row).toContainText("Ponad limit");
  await expect(page.locator(".recharts-bar-rectangle path").last()).toBeVisible();
  await expect(page.getByText("118,3%")).toBeVisible();
  await expect(page.getByText(/Rozrywka: \+36,50\szł ponad limit/)).toBeVisible();

  // Szeroka tabela przewija się w swojej karcie i nie rozpycha strony na telefonie.
  const pageWidth = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(pageWidth).toBeLessThanOrEqual(page.viewportSize()!.width);

  // Czat otwiera się i przyjmuje pytania (odpowiedź zależy od klucza API).
  await page.getByRole("button", { name: "Zapytaj o finanse" }).click();
  await expect(page.getByLabel("Twoje pytanie")).toBeFocused();
  await page.getByRole("button", { name: "Zamknij czat" }).click();

  // Edycja i usunięcie na liście wydatków.
  await page.getByRole("link", { name: "Wydatki" }).click();
  await page.getByRole("button", { name: "Edytuj wydatek Koncert" }).click();
  await page.getByLabel("Kwota (zł)").fill("100");
  await page.getByRole("button", { name: "Zapisz zmiany" }).click();
  await expect(page.getByRole("main").getByText(/^100\szł$/)).toBeVisible();
  page.once("dialog", (dialog) => dialog.accept());
  await page.getByRole("button", { name: "Usuń wydatek Koncert" }).click();
  await expect(page.getByText("0 wydatków")).toBeVisible();

  await page.getByRole("button", { name: "Wyloguj" }).click();
  await expect(page).toHaveURL("/");
  await page.goto("/dashboard");
  await expect(page).toHaveURL("/logowanie");
});
