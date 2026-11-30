import { texts } from "../content/texts";

export const MAX_IMAGE_BYTES = 5_242_880;
export const MAX_TICKET_IMAGES = 5;
export const MAX_COMMENT_IMAGES = 3;

const allowed = new Set(["image/jpeg", "image/png", "image/webp"]);

export function imageError(files: readonly File[], maxCount: number): string {
  if (files.length > maxCount) {
    return texts.attachments.tooMany;
  }
  for (const file of files) {
    if (file.type !== "" && !allowed.has(file.type)) {
      return texts.attachments.type;
    }
    if (file.size > MAX_IMAGE_BYTES || file.size === 0) {
      return texts.attachments.tooBig;
    }
  }
  return "";
}
