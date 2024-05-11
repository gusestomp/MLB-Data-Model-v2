# <center />⚾ **MLB Data Model v0.2** ⚾
---
*Still work in progress.*

Using data from various sources, assist users in searching for profitable MLB bets. Lets users see various useful stats and information about teams and users. 

<br>

## Table of Contents 
[Prerequisites](#prereq)
[Build](#build)
[Troubleshooting](#troubleshooting)

---

## <a name="prereq"></a>🔨 Prerequisites
First, ensure that `homebrew` is installed on your machine (making sure to install XCode Command Line Tools if prompted). Reference the offical <a href="https://brew.sh" target="_blank">Homebrew</a> website or maybe this helpful <a href="https://medium.com/@deepanshujangra/installing-homebrew-on-apple-silicon-a-step-by-step-guide-6e60a286d08d" target="_blank">step-by-step</a> guide if you're having trouble.

To get the current build of this project, you will need to have the following packages installed: 
- <a href="https://github.com/nvm-sh/nvm" target="_blank">nvm</a> (Node Package Manager)
  - <a href="https://nodejs.org/en" target="_blank">Node JS</a>
- <a href="www.docker.com" target="_blank">Docker</a>

---

#### <img src='https://raw.github.com/voodootikigod/logo.js/master/js.png' width='20'/> Installing Node JS 

I recommend using `nvm` to install and manage your `Node JS`. If installing using this method, making sure not to install `nvm` through `homebrew` as it causes problems down the road.

Run the following terminal command to start `nvm` installation:

    curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.39.7/install.sh | bash

This script should clone the `nvm` repository to `~/.nvm` and adds the source line to your profile (`~/.bash_profile`, `~/.zshrc`, `~/.profile`, or `~/.bashrc`). More information can be referenced on the <a href="https://github.com/nvm-sh/nvm" target="_blank">nvm github</a> page. 

You can now install the latest version of `Node JS` by running the following command: 

    nvm install --lts

Ensure that your machine's `Node JS` version is compatable with the project (**v20.xx**). 

<img src="./README_media/node_version.gif">

<hr>

#### :dolphin: Installing Docker

The easiest way to get started with Docker is by downloading the *Docker Desktop* program from their <a href="https://www.docker.com/products/docker-desktop/" target="_blank">website</a>. Making sure to download the correct version for your specific machine. 

Ensure that the Docker installation was successful by checking your machine's version of Docker. 

<img src="/README_media/docker_version.gif">

---

## <a name="build"></a>🚀 Build 

#### :dolphin: Setting up Docker 

Early builds of this project unfortunately has a lengthly setup process since the PostgreSQL database is currently run locally in a `Docker` environment.

The first step to getting this working is pulling the latest offical Docker PostgreSQL image using the following command: 

    docker pull postgres:latest

Verify installation by opening the Docker Desktop application. In the left sidebar, click on the **Images** tab where you should now see a **postgres** image. 

<img src="/README_media/docker_image.png">

---


## NEED TO FINISH ...

## <a name="troubleshooting"></a> 🆘 Troubleshooting

If you encounter errors during setup or installation, first ensure that MacOS is up to date.




