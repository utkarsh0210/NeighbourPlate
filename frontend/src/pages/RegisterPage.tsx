import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { ApiError } from "../api/client";

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [houseNo, setHouseNo] = useState("");
  const [societyId, setSocietyId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const parsedSocietyId = Number(societyId);
    if (!Number.isInteger(parsedSocietyId) || parsedSocietyId <= 0) {
      setError("Society ID should be a whole number — ask your RWA if you don't know it.");
      return;
    }

    setIsSubmitting(true);
    try {
      await register({
        name,
        phone,
        email: email || undefined,
        password,
        house_no: houseNo,
        society_id: parsedSocietyId,
      });
      navigate("/", { replace: true });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Couldn't create your account. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-page__brand">
        <h1 className="auth-page__logo">NeighbourPlate</h1>
        <p className="auth-page__tagline">Home-cooked meals, shared within your society.</p>
      </div>

      <form className="auth-page__form" onSubmit={handleSubmit}>
        <h2 className="auth-page__heading">Create your account</h2>

        {error && <div className="error-banner">{error}</div>}

        <div className="field">
          <label htmlFor="name">Full name</label>
          <input id="name" required value={name} onChange={(e) => setName(e.target.value)} placeholder="Priya Sharma" />
        </div>

        <div className="field">
          <label htmlFor="phone">Phone number</label>
          <input
            id="phone"
            type="tel"
            inputMode="numeric"
            required
            value={phone}
            onChange={(e) => setPhone(e.target.value)}
            placeholder="9876543210"
          />
        </div>

        <div className="field">
          <label htmlFor="email">Email (optional)</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="priya@example.com"
          />
        </div>

        <div className="field">
          <label htmlFor="password">Password</label>
          <input
            id="password"
            type="password"
            required
            minLength={8}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="At least 8 characters"
          />
        </div>

        <div className="field">
          <label htmlFor="houseNo">House / flat number</label>
          <input
            id="houseNo"
            required
            value={houseNo}
            onChange={(e) => setHouseNo(e.target.value)}
            placeholder="A-10"
          />
        </div>

        <div className="field">
          <label htmlFor="societyId">Society ID</label>
          <input
            id="societyId"
            type="number"
            required
            value={societyId}
            onChange={(e) => setSocietyId(e.target.value)}
            placeholder="1"
          />
          <span className="field-hint">Ask your society admin for this if you don't know it.</span>
        </div>

        <button type="submit" className="btn btn--primary btn--full" disabled={isSubmitting}>
          {isSubmitting ? "Creating account…" : "Create account"}
        </button>

        <p className="auth-page__switch">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </form>
    </div>
  );
}
