// Fausses données pour l'aperçu.
// Plus tard, elles viendront des vrais appareils.

const CHAPITRES = ["Intro", "Chapitre 1", "Chapitre 2", "Chapitre 3", "Conclusion"];

// ipAttendue : l'IP normale de l'appareil, pour voir si elle a changé
// connecte   : est-ce qu'il répond en ce moment
const APPAREILS = [
  { nom: "Anneau LED",      chapitre: "Intro",      ip: "192.168.1.21", ipAttendue: "192.168.1.21", port: 8080, connecte: true },
  { nom: "Module son",      chapitre: "Intro",      ip: "192.168.1.22", ipAttendue: "192.168.1.22", port: 8080, connecte: true },
  { nom: "Sphero Alpha",    chapitre: "Chapitre 1", ip: "192.168.1.40", ipAttendue: "192.168.1.40", port: 5000, connecte: true },
  { nom: "Sphero Beta",     chapitre: "Chapitre 1", ip: "192.168.1.47", ipAttendue: "192.168.1.41", port: 5000, connecte: true },
  { nom: "Rover",           chapitre: "Chapitre 2", ip: "192.168.1.60", ipAttendue: "192.168.1.60", port: 9000, connecte: true },
  { nom: "Machine à fumée", chapitre: "Chapitre 2", ip: "192.168.1.61", ipAttendue: "192.168.1.61", port: 8080, connecte: true },
  { nom: "Ciel étoilé",     chapitre: "Chapitre 3", ip: "192.168.1.80", ipAttendue: "192.168.1.80", port: 8080, connecte: false },
  { nom: "Bandeau final",   chapitre: "Conclusion", ip: "192.168.1.90", ipAttendue: "192.168.1.90", port: 8080, connecte: true },
];
