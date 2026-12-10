import { useState } from "react";
import {
  ArrowRight,
  Check,
  Eye,
  EyeOff,
  LockKeyhole,
  UserRound,
  ShieldCheck,
  Zap,
} from "lucide-react";

import "./css/Login.css";

function Login({ onLogin }) {
  const [identificador, setIdentificador] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [cargando, setCargando] = useState(false);

  // VALIDACIÓN DE INICIO DE SESIÓN
  async function handleSubmit(event) {
    event.preventDefault();

    setMessage("");
    setError("");

    if (!identificador.trim() || !password) {
      setError("Ingresa tu usuario o correo y contraseña.");
      return;
    }

    setCargando(true);

    try {
      const respuesta = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "same-origin",
        body: JSON.stringify({ identificador: identificador.trim(), password }),
      });
      const datos = await respuesta.json().catch(() => ({}));
      if (!respuesta.ok) {
        setPassword("");
        setError(datos.error || "No se pudo iniciar sesión.");
        return;
      }
      if (typeof onLogin === "function") {
        onLogin(datos.usuario);
      } else {
        setError("No se ha configurado el acceso al Dashboard.");
      }
    } catch (err) {
      console.error("Error de autenticación:", err);
      setError("No se pudo iniciar sesión. Intenta de nuevo.");
    } finally {
      setCargando(false);
    }
  }

  // RECUPERACIÓN DE CONTRASEÑA
  function handleForgotPassword() {
    setError("");
    setMessage(
      "La recuperación de contraseña estará disponible cuando conectemos la autenticación.",
    );
  }

  return (
    <main className="login-page">
      {/* PANEL IZQUIERDO */}
      <section
        className="login-presentation"
        aria-label="Información de Cyber-HydroVolt"
      >
        <div className="login-presentation-circle" aria-hidden="true" />
        <div className="login-presentation-wave" aria-hidden="true" />

        <div className="login-brand">
          <span className="login-brand-icon" aria-hidden="true">
            <Zap size={35} fill="currentColor" strokeWidth={1.4} />
          </span>
          <span>Cyber-HydroVolt</span>
        </div>

        <div className="login-presentation-content">
          <p className="login-eyebrow">CENTRO DE MONITOREO</p>

          <h1>
            Protege lo que
            <br />
            mantiene todo
            <br />
            <span>en movimiento.</span>
          </h1>

          <p className="login-description">
            Monitoreo inteligente y ciberprotección
            <br className="login-desktop-break" />
            para infraestructura hidroeléctrica.
          </p>

          <div className="login-benefits">
            <div className="login-benefit">
              <span className="login-benefit-icon" aria-hidden="true">
                <Check size={25} />
              </span>

              <div>
                <strong>Supervisión en tiempo real</strong>
                <span>Estado de activos y telemetría centralizada</span>
              </div>
            </div>

            <div className="login-benefit">
              <span className="login-benefit-icon" aria-hidden="true">
                <ShieldCheck size={26} />
              </span>

              <div>
                <strong>Detección de anomalías</strong>
                <span>Alertas para responder oportunamente</span>
              </div>
            </div>
          </div>
        </div>

        <p className="login-presentation-footer">
          Plataforma de monitoreo · Entorno de simulación
        </p>
      </section>

      {/* PANEL DERECHO */}
      <section className="login-access" aria-label="Acceso al sistema">
        <div className="login-background-circle" aria-hidden="true" />
        <div className="login-background-wave" aria-hidden="true" />

        <div className="login-access-inner">
          <div className="login-card">
            <p className="login-welcome">BIENVENIDO/A</p>

            <h2>Inicia sesión</h2>

            <p className="login-subtitle">
              Ingresa tus credenciales para acceder al sistema.
            </p>

            <form noValidate onSubmit={handleSubmit}>
              {/* CORREO */}
              <label htmlFor="login-email">Usuario o correo electrónico</label>

              <div className="login-input-wrapper">
                <UserRound size={21} aria-hidden="true" />

                <input
                  id="login-email"
                  type="text"
                  autoComplete="username"
                  placeholder="admin o admin@cyberhydrovolt.example"
                  value={identificador}
                  onChange={(event) => {
                    setIdentificador(event.target.value);
                    setError("");
                  }}
                  disabled={cargando}
                  required
                />
              </div>

              {/* CONTRASEÑA */}
              <label htmlFor="login-password">Contraseña</label>

              <div className="login-input-wrapper">
                <LockKeyhole size={22} aria-hidden="true" />

                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="••••••••••••"
                  value={password}
                  onChange={(event) => {
                    setPassword(event.target.value);
                    setError("");
                  }}
                  disabled={cargando}
                  required
                />

                <button
                  className="login-show-password"
                  type="button"
                  aria-label={
                    showPassword ? "Ocultar contraseña" : "Mostrar contraseña"
                  }
                  aria-pressed={showPassword}
                  onClick={() => setShowPassword((current) => !current)}
                  disabled={cargando}
                >
                  {showPassword ? <EyeOff size={23} /> : <Eye size={23} />}
                </button>
              </div>

              {/* RECUPERAR CONTRASEÑA */}
              <button
                className="login-forgot"
                type="button"
                onClick={handleForgotPassword}
                disabled={cargando}
              >
                ¿Olvidaste tu contraseña?
              </button>

              {/* INICIAR SESIÓN */}
              <button
                className="login-submit"
                type="submit"
                disabled={cargando}
              >
                <span>{cargando ? "Verificando..." : "Iniciar sesión"}</span>

                {!cargando && <ArrowRight size={23} aria-hidden="true" />}
              </button>

              {/* MENSAJES */}
              {error && (
                <p className="login-notice login-notice-error" role="alert">
                  {error}
                </p>
              )}

              {message && (
                <p className="login-notice" role="status">
                  {message}
                </p>
              )}
            </form>

            <div className="login-card-footer">
              <span className="login-status">
                <span className="login-status-dot" />
                Sistema disponible
              </span>

              <span>Entorno de simulación · Datos de prueba</span>
            </div>
          </div>

          <p className="login-access-footer">
            Acceso exclusivo para personal autorizado
          </p>
        </div>
      </section>
    </main>
  );
}

export default Login;
