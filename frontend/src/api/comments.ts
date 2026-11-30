import type { CommentCreate, CommentPage, CommentRead } from "../types/comment";
import { apiRead } from "./http";
import { parseComment, parseCommentPage } from "./parse";

export function fetchComments(
  ticketId: number,
  limit: number,
  offset: number,
): Promise<CommentPage> {
  const params = new URLSearchParams({
    limit: String(limit),
    offset: String(offset),
  });
  return apiRead(
    `/api/v1/tickets/${ticketId}/comments?${params.toString()}`,
    "GET",
    parseCommentPage,
  );
}

export function createComment(
  ticketId: number,
  data: CommentCreate,
): Promise<CommentRead> {
  return apiRead(
    `/api/v1/tickets/${ticketId}/comments`,
    "POST",
    parseComment,
    data,
  );
}
