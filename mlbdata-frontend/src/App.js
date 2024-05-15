import React from "react";
import { BrowserRouter } from "react-router-dom";
import "./App.css";
import NavBar from "./components/Navbar";

const App = () => {
  return (
    <BrowserRouter>
      <NavBar />
    </BrowserRouter>
  );
};

export default App;
