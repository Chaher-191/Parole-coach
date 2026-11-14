import type { ExerciseType, Level, ObservationType, Source, VocabStatus, CorrectionStyle } from "../api/types";

export const VOCAB_STATUS: Record<VocabStatus, string> = {
  a_decouvrir: "À découvrir",
  a_pratiquer: "À pratiquer",
  en_cours: "En cours d'acquisition",
  maitrise: "Maîtrisé",
};

export const OBSERVATION_TYPE: Record<ObservationType, string> = {
  repetition: "Répétition",
  formulation_vague: "Formulation vague",
  phrase_longue: "Phrase longue",
  structure: "Structure",
  argument_peu_developpe: "Argument à développer",
  vocabulaire: "Vocabulaire",
  expression_a_conserver: "Expression à conserver",
  amelioration_observee: "Amélioration observée",
};

export const POSITIVE_TYPES: ObservationType[] = ["expression_a_conserver", "amelioration_observee"];

export const EXERCISE_TYPE: Record<ExerciseType, string> = {
  reformuler: "Reformuler une phrase",
  expliquer_simplement: "Expliquer simplement",
  defendre_opinion: "Défendre une opinion",
  repondre_objection: "Répondre à une objection",
  developper_argument: "Développer un argument",
  reutiliser_mot: "Réutiliser un mot",
  simulation: "Simulation",
};

export const LEVEL: Record<Level, string> = {
  debutant: "Débutant",
  intermediaire: "Intermédiaire",
  avance: "Avancé",
};

export const CORRECTION: Record<CorrectionStyle, { label: string; help: string }> = {
  discret: { label: "Discret", help: "Le coach privilégie la fluidité et garde ses remarques pour le bilan." },
  equilibre: { label: "Équilibré", help: "Quelques précisions aux pauses naturelles de la conversation." },
  exigeant: { label: "Exigeant", help: "Le coach signale plus souvent les formulations imprécises." },
};

export const SOURCE: Record<Source, string> = {
  ai: "Analyse IA",
  heuristic: "Détecteur automatique",
  demo: "Démonstration (fictif)",
  user: "Vous",
};
