# NeighbourPlate — Frontend

React + TypeScript + Vite PWA frontend, wired to the FastAPI backend in `../backend`.

## Stack
- **React 19 + TypeScript** via Vite
- **react-router-dom** for client-side routing
- **axios** for API calls, with a single interceptor layer for auth + error handling
- **vite-plugin-pwa** for installable/offline app-shell support

## Setup

```bash
npm install
cp .env.example .env
# edit .env if your backend isn't running on http://localhost:8000
npm run dev
```

Make sure the backend (`../backend`) is running first — see its own README. You'll also need at least one `Society` row in the database before you can register (there's no UI for creating one yet — insert directly via SQL or the Neon dashboard).

## Project layout

```
src/
  api/
    client.ts        Single axios instance: attaches JWT, normalizes errors into ApiError
    auth.ts             register/login
    users.ts             profile
    meals.ts               post/list/get meals
    orders.ts                 place/reconfirm/cancel/mark-picked-up/mark-no-show
    ratings.ts                  submit rating
  context/
    AuthContext.tsx   Owns login/register/logout + current user, app-wide
  components/
    MealCard.tsx      The tiffin-tin signature card, used in the home feed
    BottomNav.tsx      Bottom navigation (Feed / Orders / Post / My meals / Profile)
    ProtectedRoute.tsx  Redirects to /login if not authenticated
  pages/
    LoginPage / RegisterPage
    HomeFeedPage           Browse today's meals in your society
    MealDetailPage           Place an order
    PostMealPage                Post what you're cooking
    MyOrdersPage                   Buyer view: reconfirm / cancel your orders
    MyMealsPage / MyMealDetailPage   Cook view: manage incoming orders (picked up / no-show)
    ProfilePage
  hooks/
    useFetch.ts       Shared loading/error/refetch handling for async data
  types/
    index.ts          TypeScript types mirroring the backend's Pydantic schemas
  styles/
    tokens.css        Design tokens — the "tiffin tin" visual identity
    components.css, bottom-nav.css, auth.css, meal-detail.css, orders.css, profile.css
```

## Integration notes

- **Auth**: JWT stored in `localStorage`, attached automatically to every request via an axios request interceptor. On `401`, the token is cleared and the interceptor's caller (`AuthContext`) treats the user as logged out.
- **Errors**: every failed API call is normalized into a single `ApiError` class with a human-readable `.message` (pulled from the backend's `{"detail": "..."}` response shape) — components never need to parse raw axios/HTTP errors.
- **No WebSockets, no GraphQL**: plain REST, matching the backend's design. This app's data doesn't need live push updates or flexible query shaping at this stage.
- **Society ID**: registration currently requires knowing your `society_id` as a plain number, since there's no backend endpoint yet to look up societies by name. Worth adding a `GET /api/v1/societies` endpoint + a proper picker before a real pilot launch.

## Design system

The visual identity is built around the **tiffin box (dabba)** — the literal object this app replaces digitally. Meal cards are styled like stacked steel tins (embossed seam line, stepped shadow), and the "post a meal" button in the bottom nav is styled like a tiffin clasp. Palette is warm cast-iron tones (`#1e1a16` base, turmeric gold `#e7a23d` accent) rather than a generic AI-template look. All tokens are in `src/styles/tokens.css` — change them there to re-theme the whole app.

## Verified before handoff

- `npm run build` completes cleanly (TypeScript compiles with no errors, PWA service worker generates correctly)
- Ran the built app via `npm run preview` alongside the real backend and confirmed: the app shell serves correctly, and a real cross-origin request from the frontend's origin to the backend's `/api/v1/auth/register` succeeds with the correct CORS headers — the actual integration path a browser would use.

**Not yet verified**: actual in-browser interaction (clicking through screens, form validation UX, visual rendering) — no headless browser is available in the sandbox this was built in. Worth a manual click-through pass before considering this launch-ready.

## Known gaps / next steps

- No society picker UI (see above)
- No "forgot password" flow
- No loading skeletons — currently just text ("Loading…")
- No image upload for meals (dish photos) — could use the Cloudinary free tier discussed earlier
- No push notifications for the pre-pickup reconfirmation reminder (currently the buyer has to remember to open the app and tap "I'm coming")
- No pagination on the feed / orders lists — fine at pilot scale (one society), would need it before scaling to many societies
