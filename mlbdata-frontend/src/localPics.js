import React from "react";
import theLogo from "./mlb_logo.png";
import "./App.css";

function getLogo() {
  console.log(theLogo);
  return <img src={theLogo} alt="My Retarded Logo" />;
}

export default getLogo;
