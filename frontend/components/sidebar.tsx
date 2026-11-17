
"use client";

import Link from "next/link";
import {
  Home,
  MessageCircle,
  CalendarCheck,
  Brain,
  ClipboardList,
  History,
  Settings,
  GraduationCap,
} from "lucide-react";

const menuItems = [
  { label: "Accueil", icon: Home, href: "/" },
  { label: "Assistant IA", icon: MessageCircle, href: "/chat" },
  { label: "Mes tâches", icon: CalendarCheck, href: "/tasks" },
  { label: "Cartes mentales", icon: Brain, href: "/mindmaps" },
  { label: "Quiz", icon: ClipboardList, href: "/quiz" },
  { label: "Historique", icon: History, href: "/history" },
];

export default function Sidebar() {
  return (
    <aside className="flex h-screen w-64 flex-col border-r bg-white p-5">
      {/* Logo */}
      <div className="mb-10 flex items-center gap-3">
        <div className="rounded-xl bg-blue-600 p-2 text-white">
          <GraduationCap size={25} />
        </div>
        <div>
          <h1 className="text-lg font-bold text-gray-900">StudyMate</h1>
          <p className="text-xs text-gray-500">Assistant étudiant IA</p>
        </div>
      </div>

      {/* Navigation */}
      <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-gray-400">
        Menu principal
      </p>

      <nav className="flex flex-1 flex-col gap-2">
        {menuItems.map((item) => {
          const Icon = item.icon;

          return (
            <Link
              key={item.label}
              href={item.href}
              className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium text-gray-600 transition hover:bg-blue-50 hover:text-blue-600"
            >
              <Icon size={19} />
              {item.label}
            </Link>
          );
        })}
      </nav>

      {/* Settings */}
      <Link
        href="/settings"
        className="flex items-center gap-3 rounded-lg px-3 py-3 text-sm font-medium text-gray-600 transition hover:bg-blue-50 hover:text-blue-600"
      >
        <Settings size={19} />
        Paramètres
      </Link>

      {/* Footer */}
      <div className="mt-5 border-t pt-4">
        <p className="text-xs text-gray-400">StudyMate © 2026</p>
      </div>
    </aside>
  );
}
