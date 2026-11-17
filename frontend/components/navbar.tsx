
"use client";

import { Search, Bell, User } from "lucide-react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";

export default function Navbar() {
  return (
    <header className="flex h-16 items-center justify-between border-b bg-white px-6">
      {/* Titre */}
      <div>
        <h1 className="text-lg font-semibold text-gray-800">
          Tableau de bord
        </h1>
      </div>

      {/* Recherche et actions */}
      <div className="flex items-center gap-4">
        <div className="relative w-64">
          <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
          <Input
            type="search"
            placeholder="Rechercher..."
            className="pl-9"
          />
        </div>

        <Button variant="ghost" size="icon" aria-label="Notifications">
          <Bell className="h-5 w-5" />
        </Button>

        <Button variant="outline" size="icon" aria-label="Profil utilisateur">
          <User className="h-5 w-5" />
        </Button>
      </div>
    </header>
  );
}
