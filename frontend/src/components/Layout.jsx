import { Outlet } from "react-router-dom";
import Navbar from "./Navbar.jsx";
import Footer from "./Footer.jsx";

// Wraps every page: navbar on top, footer at the bottom, page content in the middle.
export default function Layout() {
  return (
    <div className="app-shell">
      <a href="#main" className="skip-link">Skip to main content</a>
      <Navbar />
      <main id="main" className="app-main">
        <Outlet />
      </main>
      <Footer />
    </div>
  );
}