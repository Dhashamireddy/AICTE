import { Route, Routes } from "react-router-dom";
import Layout from "./components/Layout.jsx";
import Landing from "./pages/Landing.jsx";
import Apply from "./pages/Apply.jsx";
import ApplicationDashboard from "./pages/ApplicationDashboard.jsx";
import NotFound from "./pages/NotFound.jsx";

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Landing />} />
        <Route path="/apply" element={<Apply />} />
        <Route path="/applications/:id" element={<ApplicationDashboard />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}