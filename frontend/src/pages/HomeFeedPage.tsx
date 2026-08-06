import { listMeals } from "../api/meals";
import { useFetch } from "../hooks/useFetch";
import { MealCard } from "../components/MealCard";
import { useAuth } from "../context/AuthContext";

export function HomeFeedPage() {
  const { user } = useAuth();
  const { data: meals, isLoading, error, refetch } = useFetch(listMeals);

  return (
    <div className="page">
      <header className="page-header">
        <h1 className="page-title">Today's meals</h1>
        <p className="page-subtitle">
          {user ? `What your neighbors in the society are cooking` : "Loading…"}
        </p>
      </header>

      <div className="page-content">
        {error && (
          <div className="error-banner">
            {error}{" "}
            <button className="link-btn" onClick={refetch}>
              Try again
            </button>
          </div>
        )}

        {isLoading && <div className="loading-state">Loading today's meals…</div>}

        {!isLoading && !error && meals && meals.length === 0 && (
          <div className="empty-state">
            <h3>No meals posted yet</h3>
            <p>Be the first — tap the + button below to post what you're cooking.</p>
          </div>
        )}

        {!isLoading && meals && meals.length > 0 && (
          <div className="meal-list">
            {meals.map((meal) => (
              <MealCard key={meal.id} meal={meal} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
