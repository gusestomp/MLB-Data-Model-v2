// Get current date and time
var now = new Date();
var datetime = now.toLocaleDateString();

// Insert date and time into HTML
document.getElementById("datetime").innerHTML = '<h2>Games on: ' + datetime + '</h2>';

