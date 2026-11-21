import Sidebar from "../Sidebar/Sidebar.jsx";
import "./AppLayout.css";

export default function AppLayout({ children, activeSection, onNavigate }) {
  return (
    <div className="ch-app-layout">
      <Sidebar activeSection={activeSection} onNavigate={onNavigate} />
      <main className="ch-app-content">{children}</main>
    </div>
  );
}
