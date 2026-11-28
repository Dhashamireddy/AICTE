import { Link, NavLink } from "react-router-dom";
import { Landmark } from "lucide-react";

export default function Navbar() {
  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to="/" className="brand" aria-label="AICTE Assistive Portal home">
          <Landmark size={24} aria-hidden="true" />
          <span>AICTE Assistive Portal</span>
        </Link>
        <nav className="nav-links" aria-label="Main navigation">
          <NavLink to="/" end>Home</NavLink>
          <Link to="/#how-it-works" className="nav-hide-mobile">How it works</Link>
          <Link to="/#features" className="nav-hide-mobile">Features</Link>
          <Link to="/#about" className="nav-hide-mobile">About</Link>
          <Link to="/apply" className="btn btn-primary btn-small">Start application</Link>
        </nav>
      </div>
    </header>
  );
}