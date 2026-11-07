import { useState } from "react";
import {
  ArrowRight,
  Check,
  Eye,
  EyeOff,
  LockKeyhole,
  Mail,
  ShieldCheck,
  Zap,
} from "lucide-react";
import "./Login.css";

function Login({ onLogin }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [message, setMessage] = useState("");

  function handleSubmit(event) {
    event.preventDefault();
    onLogin();
  }

  function handleForgotPassword() {
    setMessage(
      "La recuperación de contraseña estará disponible cuando conectemos la autenticación.",
    );
  }

  return (
    <main className="login-page">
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
            <br className="login-desktop-break" /> para infraestructura de agua
            y energía.
          </p>

          <div className="login-benefits">
            <div className="login-benefit">
              <span className="login-benefit-icon" aria-hidden="true">
                <Check size={26} />
              </span>
              <div>
                <strong>Supervisión en tiempo real</strong>
                <span>Estado de activos y telemetría centralizada</span>
              </div>
            </div>
            <div className="login-benefit">
              <span className="login-benefit-icon" aria-hidden="true">
                <ShieldCheck size={27} />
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
              <label htmlFor="login-email">Correo institucional</label>
              <div className="login-input-wrapper">
                <Mail size={21} aria-hidden="true" />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="username"
                  placeholder="analista@correo.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </div>

              <label htmlFor="login-password">Contraseña</label>
              <div className="login-input-wrapper">
                <LockKeyhole size={22} aria-hidden="true" />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  placeholder="••••••••••••"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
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
                >
                  {showPassword ? <EyeOff size={23} /> : <Eye size={23} />}
                </button>
              </div>

              <button
                className="login-forgot"
                type="button"
                onClick={handleForgotPassword}
              >
                ¿Olvidaste tu contraseña?
              </button>

              <button className="login-submit" type="submit">
                <span>Iniciar sesión</span>
                <ArrowRight size={23} aria-hidden="true" />
              </button>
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
