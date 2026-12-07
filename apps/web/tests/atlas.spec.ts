import {expect, test} from "@playwright/test";

test("catalog search links historical details and citations", async ({page}) => {
  await page.goto("/");
  await page.getByRole("link", {name: "Explorar catálogo"}).click();
  await page.getByRole("searchbox", {name: "Buscar"}).fill("GPT-1");
  await page.getByRole("button", {name: "Aplicar filtros"}).click();
  await page.getByRole("link", {name: /GPT-1/}).click();
  await expect(page.getByRole("heading", {name: "GPT-1", exact: true})).toBeVisible();
  await expect(page.getByRole("link", {name: /2018-06-11/})).toHaveAttribute(
    "href", "https://openai.com/index/language-unsupervised/",
  );
});

test("timeline filters by modality and cutoff", async ({page}) => {
  await page.goto("/timeline");
  await page.getByLabel("Modalidad").selectOption("video");
  await page.getByLabel("Hasta").fill("2024-03-01");
  await page.getByRole("button", {name: "Aplicar filtros"}).click();
  await expect(page.getByRole("link", {name: "Sora", exact: true})).toBeVisible();
  await expect(page.getByRole("link", {name: "Sora Turbo", exact: true})).toHaveCount(0);
});

test("comparison preserves unknown and missing observations", async ({page}) => {
  await page.goto("/compare");
  await page.getByRole("combobox", {name: "Modelo 1", exact: true}).selectOption("openai/gpt-1");
  await page.getByRole("combobox", {name: "Modelo 2", exact: true}).selectOption("bfl/flux.1-schnell");
  await page.getByRole("button", {name: "Comparar", exact: true}).click();
  await expect(page.getByRole("row").filter({hasText: "FLUX.1 [schnell]"})).toContainText("Apache-2.0");
  await expect(page.getByText("Sin observaciones verificadas para esta selección.")).toBeVisible();
});

test("mobile chat returns a clickable real source and abstains", async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.goto("/chat");
  await page.getByRole("button", {name: "¿Cuándo se presentó GPT-1?"}).click();
  await page.getByRole("button", {name: "Consultar"}).click();
  await expect(page.getByRole("region", {name: "Respuesta"})).toContainText("2018-06-11");
  await expect(page.getByRole("link", {name: "[S1]", exact: true})).toHaveAttribute(
    "href", "https://openai.com/index/language-unsupervised/",
  );
  await page.getByRole("textbox", {name: "Pregunta", exact: true}).fill("¿Cuándo salió TitanFooV99?");
  await page.getByRole("button", {name: "Consultar"}).click();
  await expect(page.getByRole("heading", {name: "Sin evidencia suficiente"})).toBeVisible();
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
  expect(overflow).toBe(false);
});
