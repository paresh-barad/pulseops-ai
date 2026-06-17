import { NavLink, Outlet } from 'react-router-dom';
import Header from './Header';
import Sidebar from './Sidebar';

const navItems = [
  { to: '/', label: 'Dashboard', icon: '◉' },
  { to: '/logs', label: 'Logs', icon: '☰' },
  { to: '/alerts', label: 'Alerts', icon: '⚠' },
  { to: '/incidents', label: 'Incidents', icon: '✦' },
];

export default function DashboardLayout() {
  return (
    <div className="flex min-h-screen bg-slate-950">
      <Sidebar items={navItems} />
      <div className="flex flex-1 flex-col">
        <Header />
        <main className="flex-1 overflow-y-auto p-6">
          <Outlet />
        </main>
      </div>
    </div>
  );
}

export { NavLink };
