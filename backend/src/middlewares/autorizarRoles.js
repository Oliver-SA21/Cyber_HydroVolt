// Middleware para rutas privadas futuras. No modifica el login existente.
// Uso: router.get('/reportes', autenticarSesion, autorizarRoles('ADMIN', 'ANALISTA'), handler);
// autenticarSesion (auth.js) consulta MySQL y establece req.usuario.role_code.
export function autorizarRoles(...rolesPermitidos) {
  const permitidos = new Set(rolesPermitidos.map((rol) => String(rol).toUpperCase()));
  return (req, res, next) => {
    const rol = String(req.usuario?.role_code ?? '').toUpperCase();
    if (!rol) {
      return res.status(401).json({ error: 'Sesión no iniciada.' });
    }
    if (!permitidos.has(rol)) {
      return res.status(403).json({ error: 'No tienes permiso para acceder a este recurso.' });
    }
    next();
  };
}
