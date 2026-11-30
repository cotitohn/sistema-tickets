import { useQuery } from "@tanstack/react-query";

import { fetchMe } from "../../api/auth";

export function useSession() {
  return useQuery({
    queryKey: ["session"],
    queryFn: fetchMe,
    retry: false,
    staleTime: 30_000,
  });
}
