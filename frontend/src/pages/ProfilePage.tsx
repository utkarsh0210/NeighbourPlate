import { useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export function ProfilePage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  if (!user) return null;

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <div className="page">
      <header className="page-header">
        <h1 className="page-title">Profile</h1>
      </header>

      <div className="page-content">
        <div className="profile-card">
          <div className="profile-card__avatar" aria-hidden="true">
            {user.name.charAt(0).toUpperCase()}
          </div>
          <h2 className="profile-card__name">{user.name}</h2>
          <p className="profile-card__house">House {user.house_no}</p>

          <div className="profile-card__stats">
            <div className="profile-card__stat">
              <span className="profile-card__stat-value">{user.reliability_score.toFixed(0)}</span>
              <span className="profile-card__stat-label">Reliability</span>
            </div>
          </div>

          {user.is_order_restricted && (
            <div className="error-banner">
              Your account is temporarily restricted from placing orders due to repeated no-shows or late
              cancellations.
            </div>
          )}

          <dl className="profile-card__details">
            <div>
              <dt>Phone</dt>
              <dd>{user.phone}</dd>
            </div>
            {user.email && (
              <div>
                <dt>Email</dt>
                <dd>{user.email}</dd>
              </div>
            )}
          </dl>
        </div>

        <button className="btn btn--secondary btn--full" onClick={handleLogout}>
          Log out
        </button>
      </div>
    </div>
  );
}
