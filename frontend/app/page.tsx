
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
} from "lucide-react";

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

export default function Home() {
  return (
    <div className="flex min-h-screen bg-gray-50">
      <Sidebar />

      <div className="flex flex-1 flex-col">
        <Navbar />

        <main className="flex-1 p-8">
          <div className="mb-8">
            <h2 className="text-2xl font-bold text-gray-800">
              Bienvenue sur StudyMate !
            </h2>
            <p className="mt-2 text-gray-500">
              Retrouvez toutes vos activités étudiantes au même endroit.
            </p>
          </div>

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
        </main>
      </div>
    </div>
  );
}
