import type { AttachmentPage, AttachmentRead } from "../types/attachment";
import { apiRead, apiReadForm } from "./http";
import { parseAttachment, parseAttachmentPage } from "./parse";

export function fetchAttachments(ticketId: number): Promise<AttachmentPage> {
  return apiRead(
    `/api/v1/tickets/${ticketId}/attachments?limit=100&offset=0`,
    "GET",
    parseAttachmentPage,
  );
}

export function uploadAttachment(
  ticketId: number,
  file: File,
  commentId?: number,
): Promise<AttachmentRead> {
  const body = new FormData();
  body.append("file", file);
  if (commentId !== undefined) {
    body.append("comment_id", String(commentId));
  }
  return apiReadForm(
    `/api/v1/tickets/${ticketId}/attachments`,
    body,
    parseAttachment,
  );
}

export async function uploadAttachments(
  ticketId: number,
  files: readonly File[],
  commentId?: number,
): Promise<void> {
  for (const file of files) {
    await uploadAttachment(ticketId, file, commentId);
  }
}
