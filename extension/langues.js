// Langues et niveaux affichés. Les codes viennent de la table « langues » de la base.

export const LANGUES = {
  en: {
    nom: "Anglais",
    voix: "en-US", // Prononciation du quiz (F09).
    tests: [
      { nom: "EF SET", url: "https://www.efset.org/" },
      { nom: "Cambridge", url: "https://www.cambridgeenglish.org/test-your-english/" },
      { nom: "DIALANG", url: "https://dialang.net/" },
    ],
  },
  es: {
    nom: "Espagnol",
    voix: "es-ES",
    tests: [
      { nom: "Sprachcaffe", url: "https://www.sprachcaffe.com/english/language-test/spanish-test.htm" },
      { nom: "DIALANG", url: "https://dialang.net/" },
    ],
  },
};

export const NIVEAUX = {
  A1: "Débutant",
  A2: "Élémentaire",
  B1: "Intermédiaire",
  B2: "Indépendant",
  C1: "Avancé",
};
