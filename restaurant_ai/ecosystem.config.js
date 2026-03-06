module.exports = {
    apps: [
      {
        name: "fastapi-backend",
        script: "/home/ubuntu/Smart_Restaurant/venv/bin/uvicorn",
        args: "chat_api:app --host 0.0.0.0 --port 8000",
        cwd: "/home/ubuntu/Smart_Restaurant/",
        interpreter: "none",
        watch: false,
        autorestart: true,
        max_restarts: 3,
        env: {
          PYTHONUNBUFFERED: "1"
        }
      },
      {
        name: "react-frontend",
        script: "/home/ubuntu/.local/share/pnpm/serve",
        args: "-s build -l 3000",
        cwd: "/home/ubuntu/Smart_Restaurant/restaurant_ai",
        interpreter: "none",
        watch: false,
        autorestart: true,
        max_restarts: 3,
        env: {
          NODE_ENV: "production"
        }
      }
    ]
  }
  