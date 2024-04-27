import React from "react";
import "./App.css";
import MLBData from "./mlbData";

function App() {
  return (
    <div className="App">
      <header>
        <div class="container-nav">
          <img src={require("./mlb_logo.png")} alt="My Retarded Logo" />
          <nav>
            <ul>
              <li>
                <a href="#">Search Games</a>
              </li>
              <li>
                <a href="#">Player Stats</a>
              </li>
              <li>
                <a href="#">Team Stats</a>
              </li>
              <li>
                <a href="#">Extra</a>
              </li>
            </ul>
          </nav>
        </div>
      </header>
      <MLBData />
    </div>
  );
}

export default App;
