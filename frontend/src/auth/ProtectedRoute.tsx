import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { useAuth } from "./AuthContext";

interface Props {
  children: ReactNode;
  supervisorOnly?: boolean;
}

export function ProtectedRoute({ children, supervisorOnly = false }: Props) {
  const { session, isSupervisor } = useAuth();
  if (!session) return <Navigate to="/login" replace />;
  if (supervisorOnly && !isSupervisor) return <Navigate to="/" replace />;
  return <>{children}</>;
}
