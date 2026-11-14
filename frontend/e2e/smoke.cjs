/* Parcours de bout en bout dans un vrai navigateur (Playwright).
 * Prérequis : backend sur :8000 et frontend sur :5173 (voir README).
 * Usage : node e2e/smoke.cjs [dossier_captures]
 */
const { chromium } = require("playwright");
const BASE = process.env.E2E_BASE ?? "http://localhost:5173";
const OUT = process.argv[2] ?? "e2e-screens";
require("fs").mkdirSync(OUT, { recursive: true });

function check(cond, msg) {
  if (!cond) throw new Error("ÉCHEC : " + msg);
  console.log("  ✓ " + msg);
}

(async () => {
  const browser = await chromium.launch();
  const errors = [];
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 860 } });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("console", (m) => m.type() === "error" && errors.push(m.text()));

  console.log("Mode démonstration");
  await page.goto(BASE);
  await page.getByRole("button", { name: "Essayer le mode démonstration" }).click();
  await page.getByText("Mode démonstration").first().waitFor();
  await page.getByText("Séances terminées").waitFor();
  check(await page.getByText("Dernières observations du coach").isVisible(), "tableau de bord affiché");
  await page.screenshot({ path: `${OUT}/01-dashboard.png`, fullPage: true });

  console.log("Démarrer une séance, envoyer un message, terminer");
  await page.getByRole("link", { name: "Coach IA" }).click();
  await page.getByRole("button", { name: /Le télétravail/ }).click();
  await page.getByText("Séance en cours").waitFor();
  check(await page.getByText("Réponse pré-écrite (démo, pas d'IA)").first().isVisible(), "réponse de démo explicitement signalée");
  await page.getByLabel("Votre message").fill("Je pense que le télétravail aide à se concentrer, mais il y a plein de trucs qui manquent, genre les discussions.");
  await page.getByRole("button", { name: "Envoyer" }).click();
  await page.getByText("Pouvez-vous illustrer").waitFor();
  check(true, "message envoyé et réponse reçue");
  await page.screenshot({ path: `${OUT}/02-conversation.png`, fullPage: true });
  await page.getByRole("button", { name: "Terminer" }).click();
  await page.getByRole("button", { name: "Terminer et analyser" }).click();
  await page.getByText("Séance terminée — voici votre bilan").waitFor();
  check(await page.getByText("Formulation vague").first().isVisible(), "analyse : formulation vague détectée");
  check(await page.getByText(/Analyse IA non réalisée/).isVisible(), "absence d'IA signalée dans le bilan");
  await page.screenshot({ path: `${OUT}/03-bilan.png`, fullPage: true });

  console.log("Consulter une analyse fictive avec reformulation");
  await page.getByRole("link", { name: "Historique" }).first().click();
  await page.getByRole("link", { name: /Faut-il apprendre toute sa vie/ }).click();
  await page.getByText("prendre du retard sur les évolutions de notre société").first().waitFor();
  check(true, "reformulation affichée");
  await page.screenshot({ path: `${OUT}/04-reformulation.png`, fullPage: true });

  console.log("Retrouver une séance");
  await page.getByRole("link", { name: "Historique" }).first().click();
  await page.getByLabel("Rechercher un sujet").fill("télétravail");
  await page.getByLabel("Rechercher un sujet").press("Enter");
  await page.waitForTimeout(400);
  check((await page.locator("a[href^='/historique/']").count()) === 2, "recherche : 2 séances « télétravail »");

  console.log("Enregistrer du vocabulaire");
  await page.getByRole("link", { name: "Vocabulaire" }).first().click();
  await page.getByRole("button", { name: "Ajouter" }).click();
  await page.getByLabel("Mot ou expression d'origine").fill("montrer");
  await page.getByLabel("Formulation alternative").fill("mettre en lumière");
  await page.getByLabel("Définition simple").fill("Faire apparaître clairement.");
  await page.getByRole("button", { name: "Enregistrer" }).click();
  await page.getByText("au lieu de « montrer »").waitFor();
  await page.getByLabel("Rechercher dans le carnet").fill("lumière");
  await page.waitForTimeout(400);
  check((await page.locator("li", { hasText: "mettre en lumière" }).count()) === 1, "mot ajouté et retrouvé par recherche");
  await page.getByRole("tab", { name: "Réviser" }).click();
  await page.getByRole("button", { name: "Afficher la réponse" }).click();
  await page.getByRole("button", { name: "Je l'avais" }).click();
  await page.getByText(/Carte 2 sur/).waitFor();
  check(true, "révision d'une carte");

  console.log("Exercices et progression");
  await page.getByRole("link", { name: "Exercices" }).first().click();
  await page.getByRole("button", { name: "Proposer des exercices" }).first().click();
  await page.getByText(/À faire \(4\)/).waitFor();
  check(true, "4 exercices générés");
  await page.screenshot({ path: `${OUT}/05-exercices.png`, fullPage: true });
  await page.getByRole("link", { name: "Progression" }).first().click();
  await page.getByText("Comparaisons entre activités similaires").waitFor();
  await page.screenshot({ path: `${OUT}/06-progression.png`, fullPage: true });

  console.log("Compte réel sans clé d'API");
  await page.getByRole("button", { name: "Quitter la démo" }).click();
  await page.getByRole("button", { name: "Créer un compte" }).click();
  await page.getByLabel("Prénom ou pseudonyme").fill("Sam");
  await page.getByLabel("Adresse e-mail").fill(`sam-${Date.now()}@example.com`);
  await page.getByLabel("Mot de passe").fill("motdepasse-solide");
  await page.getByRole("button", { name: "Créer mon compte" }).click();
  await page.getByRole("link", { name: "Tableau de bord" }).click();
  await page.getByText("Pas encore d'activité").waitFor();
  check(true, "tableau de bord vide sans fausses statistiques");
  await page.getByRole("link", { name: "Coach IA" }).click();
  await page.getByText("Coach IA indisponible").waitFor();
  check(true, "message explicite sans clé d'API");

  console.log("Mobile, thème sombre");
  const mctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: "dark", deviceScaleFactor: 2 });
  const m = await mctx.newPage();
  m.on("pageerror", (e) => errors.push(e.message));
  await m.goto(BASE);
  await m.getByRole("button", { name: "Essayer le mode démonstration" }).click();
  await m.getByText("Séances terminées").waitFor();
  const overflow = await m.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
  check(!overflow, "pas de défilement horizontal sur mobile");
  await m.screenshot({ path: `${OUT}/07-mobile-dark.png`, fullPage: true });
  await m.goto(BASE + "/historique");
  await m.getByRole("link", { name: /Faut-il apprendre/ }).click();
  await m.getByText("Reformulation proposée").first().waitFor();
  await m.screenshot({ path: `${OUT}/08-mobile-bilan.png`, fullPage: true });

  check(errors.length === 0, "aucune erreur JavaScript" + (errors.length ? " : " + errors.join(" | ") : ""));
  await browser.close();
  console.log("Parcours E2E réussi.");
})().catch((e) => {
  console.error(e.message);
  process.exit(1);
});
