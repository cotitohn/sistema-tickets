export type Rol = "tecnico" | "cliente";

export interface UserRead {
  id: number;
  nombre: string;
  email: string;
  rol: Rol;
  activo: boolean;
  debe_cambiar_password: boolean;
  created_at: string;
}

export interface UserPage {
  items: UserRead[];
  total: number;
  limit: number;
  offset: number;
}

export interface UserCreate {
  nombre: string;
  email: string;
  password: string;
  rol: Rol;
}

export interface UserUpdate {
  nombre?: string;
  rol?: Rol;
  activo?: boolean;
}
