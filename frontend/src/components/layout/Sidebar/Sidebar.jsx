
import {
  Zap,
  UserRound,
  LogOut,
} from "lucide-react";

import { useAuth } from "../../../context/AuthContext.jsx";

import { obtenerMenuPorRol } from "../../../config/menuConfig.js";

import { getRoleDisplayName } from "../../../constants/roles.js";

export default function Sidebar({
  activeSection,
  onNavigate,
}) {
  const { usuario, cerrarSesion } = useAuth();

  if (!usuario) return null;

  // Opciones permitidas para el rol actual
  // La pantalla Usuarios todavía no está implementada.
  const menuItems = obtenerMenuPorRol(usuario.rol)
    .filter((item) => item.section !== "usuarios");

  return (
    <aside className="ch-sidebar">
      <div className="ch-brand">
        <span className="ch-brand-logo">
          <Zap
            size={27}
            fill="currentColor"
            strokeWidth={1.7}
          />
        </span>

        <span>Cyber-HydroVolt</span>
      </div>

      <nav
        className="ch-nav"
        aria-label="Menú principal"
      >
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <button
              key={item.section}
              type="button"
              className={`ch-nav-button ${
                activeSection === item.label
                  ? "is-active"
                  : ""
              }`}
              onClick={() => onNavigate(item.label)}
            >
              <Icon
                size={21}
                strokeWidth={1.9}
              />

              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="ch-profile">
        <div className="ch-user-row">
          <span className="ch-avatar">
            <UserRound size={25} />
          </span>

          <div>
            <strong>
              {usuario.nombre || "Usuario"}
            </strong>

            <small>
              Rol: {getRoleDisplayName(usuario.rol)}
            </small>
          </div>
        </div>

        <small className="ch-online">
          <span className="ch-live-dot" />
          Sistema operativo
        </small>

        <button
          className="ch-logout"
          type="button"
          onClick={cerrarSesion}
        >
          <LogOut size={16} />
          Cerrar sesión
        </button>
      </div>
    </aside>
  );
}
