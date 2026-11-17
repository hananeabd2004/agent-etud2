
import Sidebar from "@/components/sidebar";
import Navbar from "@/components/navbar";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  CheckSquare,
  Brain,
  ClipboardList,
  MessageCircle,
  Clock,
  ArrowRight,
  Sparkles,
  Plus,
} from "lucide-react";
import Link from "next/link";

const dashboardCards = [
  {
    title: "Mes tâches",
    value: "0",
    description: "Tâches à réaliser",
    icon: CheckSquare,
  },
  {
    title: "Quiz",
    value: "0",
    description: "Quiz générés",
    icon: ClipboardList,
  },
  {
    title: "Cartes mentales",
    value: "0",
    description: "Cartes créées",
    icon: Brain,
  },
  {
    title: "Assistant IA",
    value: "0",
    description: "Conversations",
    icon: MessageCircle,
  },
];

const quickAccess = [
  {
    title: "Discuter avec l'IA",
    description: "Poser une question à votre assistant",
    icon: MessageCircle,
    href: "/chat",
  },
  {
    title: "Ajouter une tâche",
    description: "Organiser votre travail",
    icon: Plus,
    href: "/tasks",
  },
  {
    title: "Générer un quiz",
    description: "Tester vos connaissances",
    icon: ClipboardList,
    href: "/quiz",
  },
  {
    title: "Créer une carte mentale",
    description: "Visualiser vos idées",
    icon: Brain,
    href: "/mindmaps",
  },
];

export default function Home() {
  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <Navbar />

        <main className="flex-1 space-y-8 p-8">
          {/* Welcome */}
          <section>
            <h2 className="text-2xl font-bold text-gray-800">
              Bienvenue sur StudyMate !
            </h2>
            <p className="mt-2 text-gray-500">
              Retrouvez toutes vos activités étudiantes au même endroit.
            </p>
          </section>

          {/* Statistics */}
          <section>
            <h3 className="mb-4 text-lg font-semibold text-gray-800">
              Vue d'ensemble
            </h3>

            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 xl:grid-cols-4">
              {dashboardCards.map((item) => {
                const Icon = item.icon;

                return (
                  <Card key={item.title}>
                    <CardHeader className="flex flex-row items-center justify-between">
                      <CardTitle className="text-sm font-medium">
                        {item.title}
                      </CardTitle>
                      <Icon className="h-5 w-5 text-blue-600" />
                    </CardHeader>

                    <CardContent>
                      <div className="text-3xl font-bold">
                        {item.value}
                      </div>
                      <p className="mt-1 text-sm text-gray-500">
                        {item.description}
                      </p>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </section>

          {/* Quick access */}
          <section>
            <h3 className="mb-4 text-lg font-semibold text-gray-800">
              Accès rapide
            </h3>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {quickAccess.map((item) => {
                const Icon = item.icon;

                return (
                  <Link href={item.href} key={item.title}>
                    <Card className="h-full cursor-pointer transition hover:border-blue-300 hover:shadow-md">
                      <CardContent className="flex items-center gap-4 p-5">
                        <div className="rounded-xl bg-blue-50 p-3 text-blue-600">
                          <Icon className="h-6 w-6" />
                        </div>

                        <div className="flex-1">
                          <h4 className="font-semibold text-gray-800">
                            {item.title}
                          </h4>
                          <p className="mt-1 text-sm text-gray-500">
                            {item.description}
                          </p>
                        </div>

                        <ArrowRight className="h-5 w-5 text-gray-400" />
                      </CardContent>
                    </Card>
                  </Link>
                );
              })}
            </div>
          </section>

          {/* Recent activities */}
          <section>
            <h3 className="mb-4 text-lg font-semibold text-gray-800">
              Activités récentes
            </h3>

            <Card>
              <CardContent className="flex flex-col items-center justify-center py-10 text-center">
                <div className="mb-3 rounded-full bg-blue-50 p-4">
                  <Clock className="h-7 w-7 text-blue-600" />
                </div>

                <h4 className="font-semibold text-gray-800">
                  Aucune activité récente
                </h4>

                <p className="mt-2 text-sm text-gray-500">
                  Vos dernières activités apparaîtront ici.
                </p>
              </CardContent>
            </Card>
          </section>
        </main>
      </div>
    </div>
  );
}
