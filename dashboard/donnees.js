// Les appareils du projet. Leur état arrive en direct via dashboard/serveur.py.
// Pour ajouter un appareil : une ligne ici (même nom que celui que son programme envoie).
// chapitre (facultatif) : les appareils du même chapitre sont regroupés sous ce titre.

const APPAREILS = [
  { nom: "Rover", connexion: "Bluetooth (relié au PC)", camera: true },
  { nom: "Disque", connexion: "ESP32 · WebSocket", chapitre: "Chapitre 3 · Philosophie" },
  { nom: "Stèle", connexion: "ESP32 · WebSocket", chapitre: "Chapitre 3 · Philosophie" },
];
