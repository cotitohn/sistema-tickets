export interface AttachmentRead {
  id: number;
  ticket_id: number;
  comment_id: number | null;
  autor_id: number;
  autor_nombre: string;
  nombre_original: string;
  tipo_mime: string;
  tamano_bytes: number;
  created_at: string;
}

export interface AttachmentPage {
  items: AttachmentRead[];
  total: number;
  limit: number;
  offset: number;
}
