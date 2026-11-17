
"use client";

import { useState } from "react";
import { Card } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Plus, Trash2, ListTodo } from "lucide-react";

type Task = {
  id: number;
  title: string;
  completed: boolean;
};

export default function TasksPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [newTask, setNewTask] = useState("");

  function addTask() {
    if (!newTask.trim()) return;

    setTasks([
      ...tasks,
      {
        id: Date.now(),
        title: newTask.trim(),
        completed: false,
      },
    ]);

    setNewTask("");
  }

  function toggleTask(id: number) {
    setTasks((currentTasks) =>
      currentTasks.map((task) =>
        task.id === id
          ? { ...task, completed: !task.completed }
          : task
      )
    );
  }

  function deleteTask(id: number) {
    setTasks((currentTasks) =>
      currentTasks.filter((task) => task.id !== id)
    );
  }

  const completedCount = tasks.filter((task) => task.completed).length;

  return (
    <div className="space-y-6 p-6">
      <div>
        <h1 className="text-2xl font-bold">Mes tâches</h1>
        <p className="text-muted-foreground">
          Organise ton travail et suis ta progression.
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card className="p-4">
          <p className="text-sm text-muted-foreground">Total des tâches</p>
          <p className="mt-2 text-2xl font-bold">{tasks.length}</p>
        </Card>

        <Card className="p-4">
          <p className="text-sm text-muted-foreground">Terminées</p>
          <p className="mt-2 text-2xl font-bold">{completedCount}</p>
        </Card>

        <Card className="p-4">
          <p className="text-sm text-muted-foreground">En attente</p>
          <p className="mt-2 text-2xl font-bold">
            {tasks.length - completedCount}
          </p>
        </Card>
      </div>

      <Card className="p-5">
        <h2 className="mb-4 font-semibold">Ajouter une tâche</h2>

        <div className="flex gap-2">
          <Input
            placeholder="Exemple : Réviser le cours de NLP..."
            value={newTask}
            onChange={(e) => setNewTask(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter") addTask();
            }}
          />

          <Button onClick={addTask} disabled={!newTask.trim()}>
            <Plus className="mr-2 h-4 w-4" />
            Ajouter
          </Button>
        </div>
      </Card>

      <Card className="p-5">
        <div className="mb-4 flex items-center gap-2">
          <ListTodo className="h-5 w-5" />
          <h2 className="font-semibold">Ma liste de tâches</h2>
        </div>

        {tasks.length === 0 ? (
          <p className="py-8 text-center text-sm text-muted-foreground">
            Aucune tâche pour le moment. Ajoute ta première tâche !
          </p>
        ) : (
          <div className="space-y-3">
            {tasks.map((task) => (
              <div
                key={task.id}
                className="flex items-center justify-between gap-3 rounded-lg border p-3"
              >
                <div className="flex min-w-0 items-center gap-3">
                  <input
                    type="checkbox"
                    checked={task.completed}
                    onChange={() => toggleTask(task.id)}
                    className="h-4 w-4 cursor-pointer"
                  />

                  <span
                    className={
                      task.completed
                        ? "break-words text-muted-foreground line-through"
                        : "break-words"
                    }
                  >
                    {task.title}
                  </span>
                </div>

                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => deleteTask(task.id)}
                  aria-label="Supprimer la tâche"
                >
                  <Trash2 className="h-4 w-4 text-destructive" />
                </Button>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
