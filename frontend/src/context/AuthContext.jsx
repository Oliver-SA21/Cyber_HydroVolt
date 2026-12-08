import { createContext, useContext, useEffect, useState } from "react";

import { hasPermission } from "../constants/permissions.js";
import { normalizarRolesBackend } from "../constants/roles.js";
import { iniciarSesionApi, obtenerPerfilApi } from "../api/auth.js";
import { clearToken, getToken } from "../api/client.js";

const AuthContext = createContext(null);

// Traduce el perfil de la API (UserOut) al usuario que consumen las pantallas.
function construirUsuario(perfil) {
  if (!perfil) return null;

  const rol = normalizarRolesBackend(perfil.roles);
  if (!rol) return null;

  return {
    id: perfil.id,
    username: perfil.username,
    nombre: perfil.display_name || perfil.username,
    rol,
    rolesBackend: Array.isArray(perfil.roles) ? perfil.roles : [],
    activo: perfil.is_active,
  };
}

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null);
  // Si hay un token guardado, la sesión se valida contra /auth/me antes de
  // mostrar el login para evitar un parpadeo de "sin sesión".
  const [restaurando, setRestaurando] = useState(() => Boolean(getToken()));

  useEffect(() => {
    if (!getToken()) {
      setRestaurando(false);
      return undefined;
    }

    let vigente = true;

    obtenerPerfilApi()
      .then((perfil) => {
        if (!vigente) return;

        const usuarioApi = construirUsuario(perfil);
        if (usuarioApi) {
          setUsuario(usuarioApi);
        } else {
          clearToken();
        }
      })
      .catch(() => {
        // Token ausente, inválido o expirado: se descarta y se pide login.
        if (vigente) clearToken();
      })
      .finally(() => {
        if (vigente) setRestaurando(false);
      });

    return () => {
      vigente = false;
    };
  }, []);

  // Autenticación real: AUTH-01 + AUTH-02.
  async function iniciarSesion(username, password) {
    try {
      await iniciarSesionApi(username.trim(), password);
      const perfil = await obtenerPerfilApi();
      const usuarioApi = construirUsuario(perfil);

      if (!usuarioApi) {
        clearToken();
        throw new Error(
          "El usuario no tiene un rol reconocido por la interfaz.",
        );
      }

      setUsuario(usuarioApi);
      return usuarioApi;
    } catch (error) {
      clearToken();
      throw error;
    }
  }

  function cerrarSesion() {
    // El backend no expone un endpoint de logout/revocación; se descarta el
    // token local. La cookie HttpOnly caduca con el tiempo de vida del JWT.
    clearToken();
    setUsuario(null);
  }

  function puede(permiso) {
    if (!usuario) return false;

    return hasPermission(usuario.rol, permiso);
  }

  return (
    <AuthContext.Provider
      value={{
        usuario,
        iniciarSesion,
        cerrarSesion,
        puede,
        restaurando,
        autenticado: Boolean(usuario),
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const contexto = useContext(AuthContext);

  if (!contexto) {
    throw new Error("useAuth debe utilizarse dentro de AuthProvider");
  }

  return contexto;
}
