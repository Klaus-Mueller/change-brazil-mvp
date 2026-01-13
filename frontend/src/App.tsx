import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { OverviewPage } from "./pages/OverviewPage";
import { SearchPage } from "./pages/SearchPage";
import { DeputyPage } from "./pages/DeputyPage";
import { SupplierPage } from "./pages/SupplierPage";
import { TypePage } from "./pages/TypePage";
import { AboutPage } from "./pages/AboutPage";
import { ContactPage } from "./pages/ContactPage";
import { SupportPage } from "./pages/SupportPage";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/buscar" element={<SearchPage />} />
        <Route path="/deputados/:id" element={<DeputyPage />} />
        <Route path="/fornecedores/:id" element={<SupplierPage />} />
        <Route path="/deputados/:deputyId/tipos/:tipo" element={<TypePage />} />
        <Route path="/sobre" element={<AboutPage />} />
        <Route path="/contato" element={<ContactPage />} />
        <Route path="/apoie" element={<SupportPage />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}


