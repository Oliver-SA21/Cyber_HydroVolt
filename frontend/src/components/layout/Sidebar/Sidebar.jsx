import { useState } from "react";

import {
  Zap,
  UserRound,
  LogOut,
  PanelLeftClose,
  PanelLeftOpen,
} from "lucide-react";

import { useAuth } from "../../../context/AuthContext.jsx";
import { obtenerMenuPorRol } from "../../../config/menuConfig.js";
import { getRoleDisplayName } from "../../../constants/roles.js";

import "./Sidebar.css";

export default function Sidebar({ activeSection, onNavigate }) {
  const { usuario, cerrarSesion } = useAuth();

  // Abierto por defecto
  const [expandido, setExpandido] = useState(true);

  if (!usuario) return null;

  const menuItems = obtenerMenuPorRol(usuario.rol).filter(
    (item) => item.section !== "usuarios",
  );

  return (
    <aside
      className={`ch-sidebar ${
        expandido ? "ch-sidebar-expanded" : "ch-sidebar-collapsed"
      }`}
      aria-label="Barra lateral de navegación"
    >
      {/* ENCABEZADO */}
      <div className="ch-sidebar-header">
        <div className="ch-sidebar-brand">
          <span className="ch-sidebar-logo">
            <Zap size={23} fill="currentColor" strokeWidth={1.7} />
          </span>

          <span className="ch-sidebar-label ch-sidebar-brand-name">
            Cyber-HydroVolt
          </span>
        </div>

        <button
          type="button"
          className="ch-sidebar-toggle"
          onClick={() => setExpandido((actual) => !actual)}
          aria-label={expandido ? "Contraer menú" : "Expandir menú"}
          aria-expanded={expandido}
          title={expandido ? "Contraer menú" : "Expandir menú"}
        >
          {expandido ? (
            <PanelLeftClose size={21} />
          ) : (
            <PanelLeftOpen size={21} />
          )}
        </button>
      </div>

      {/* NAVEGACIÓN */}
      <nav className="ch-sidebar-nav" aria-label="Menú principal">
        {menuItems.map((item) => {
          const Icon = item.icon;

          const activo =
            activeSection === item.label || activeSection === item.section;

          return (
            <button
              key={item.section}
              type="button"
              className={`ch-sidebar-item ${activo ? "is-active" : ""}`}
              onClick={() => onNavigate(item.label)}
              title={!expandido ? item.label : undefined}
              aria-label={item.label}
              aria-current={activo ? "page" : undefined}
            >
              <span className="ch-sidebar-icon">
                <Icon size={21} strokeWidth={1.9} />
              </span>

              <span className="ch-sidebar-label ch-sidebar-item-label">
                {item.label}
              </span>
            </button>
          );
        })}
      </nav>

      {/* PERFIL */}
      <div className="ch-sidebar-footer">
        <div className="ch-sidebar-user">
          <span className="ch-sidebar-avatar">
            <UserRound size={22} />
          </span>

          <div className="ch-sidebar-label ch-sidebar-user-info">
            <strong>{usuario.nombre || "Usuario"}</strong>
            <small>{getRoleDisplayName(usuario.rol)}</small>
          </div>
        </div>

        <div className="ch-sidebar-label ch-sidebar-online">
          <span className="ch-sidebar-online-dot" />
          Sistema operativo
        </div>

        <button
          type="button"
          className="ch-sidebar-logout"
          onClick={cerrarSesion}
          title="Cerrar sesión"
          aria-label="Cerrar sesión"
        >
          <span className="ch-sidebar-icon">
            <LogOut size={20} />
          </span>

          <span className="ch-sidebar-label">Cerrar sesión</span>
        </button>
      </div>
    </aside>
  );
}
