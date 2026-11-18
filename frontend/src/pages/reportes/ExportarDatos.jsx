import { useState } from "react";
import { Modal, btn, blueBtn, field, C } from "../centro_alertas/UI.jsx";
export default function ExportarDatos({ onClose, onExport }) {
  const [formato, setFormato] = useState("CSV"),
    [periodo, setPeriodo] = useState("Últimos 7 días"),
    [sensor, setSensor] = useState("Todos"),
    [alertas, setAlertas] = useState(true),
    [ia, setIA] = useState(false),
    [ciber, setCiber] = useState(true);
  return (
    <Modal
      title="Exportar datos"
      onClose={onClose}
      footer={
        <>
          <button style={{ ...btn, flex: 1 }} onClick={onClose}>
            Cancelar
          </button>
          <button
            style={{ ...blueBtn, flex: 1 }}
            onClick={() =>
              onExport({ formato, periodo, sensor, alertas, ia, ciber })
            }
          >
            Exportar
          </button>
        </>
      }
    >
      <div>
        Formato
        <div style={{ display: "flex", gap: 11, margin: "10px 0 22px" }}>
          {["CSV", "PDF", "Excel"].map((x) => (
            <button
              key={x}
              style={{
                ...btn,
                background: x === formato ? "#e5f2ff" : "white",
                color: x === formato ? C.blue : C.ink,
              }}
              onClick={() => setFormato(x)}
            >
              {x}
            </button>
          ))}
        </div>
      </div>
      {[
        [
          "Periodo",
          periodo,
          setPeriodo,
          ["Últimos 7 días", "Últimas 24 horas", "Últimos 30 días"],
        ],
        [
          "Sensores",
          sensor,
          setSensor,
          ["Todos", "Temperatura T1", "Potencia", "Presión", "Caudal"],
        ],
      ].map(([label, value, set, ops]) => (
        <label
          key={label}
          style={{ display: "block", color: C.muted, margin: "23px 0" }}
        >
          {label}
          <select
            value={value}
            onChange={(e) => set(e.target.value)}
            style={{ ...field, display: "block", width: "100%", marginTop: 7 }}
          >
            {ops.map((o) => (
              <option key={o}>{o}</option>
            ))}
          </select>
        </label>
      ))}
      {[
        ["Incluir alertas", alertas, setAlertas],
        ["Incluir clasificaciones de IA", ia, setIA],
        ["Incluir eventos de ciberseguridad", ciber, setCiber],
      ].map(([label, v, set]) => (
        <label key={label} style={{ display: "block", margin: "16px 0" }}>
          <input
            type="checkbox"
            checked={v}
            onChange={(e) => set(e.target.checked)}
            style={{ marginRight: 13 }}
          />
          {label}
        </label>
      ))}
      <p style={{ color: C.muted, fontSize: 15 }}>
        Se exportan únicamente los registros de ejemplo disponibles en este
        frontend.
      </p>
    </Modal>
  );
}