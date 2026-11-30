import { HealthStatus } from "../components/HealthStatus";
import { texts } from "../content/texts";

export function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-xl flex-col justify-center px-6 py-16">
      <h1 className="text-3xl font-semibold tracking-tight">{texts.home.title}</h1>
      <p className="mt-3 text-lg">{texts.home.subtitle}</p>
      <div className="mt-8">
        <HealthStatus />
      </div>
    </main>
  );
}
