export interface CommentCreate {
  mensaje: string;
}

export interface CommentRead {
  id: number;
  ticket_id: number;
  autor_id: number;
  autor_nombre: string;
  mensaje: string;
  created_at: string;
}

export interface CommentPage {
  items: CommentRead[];
  total: number;
  limit: number;
  offset: number;
}
