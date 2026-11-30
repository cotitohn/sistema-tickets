import { texts } from "./texts";

export function tiempoRelativo(iso: string, ahora = Date.now()): string {
  const momento = new Date(iso).getTime();
  if (Number.isNaN(momento)) {
    return iso;
  }
  const minutos = Math.round((ahora - momento) / 60000);
  if (minutos < 1) {
    return texts.time.now;
  }
  if (minutos < 60) {
    return texts.time.minutes(minutos);
  }
  const horas = Math.round(minutos / 60);
  if (horas < 24) {
    return texts.time.hours(horas);
  }
  return texts.time.days(Math.round(horas / 24));
}
