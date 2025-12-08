@echo off
REM Docker Deployment Script for Recommendation System (Windows)

setlocal enabledelayedexpansion

echo.
echo ==========================================
echo Recommendation System - Docker Deployment
echo ==========================================
echo.

REM Check if .env file exists
if not exist .env (
    echo [WARNING] .env file not found!
    if exist .env.example (
        echo [INFO] Creating .env from .env.example...
        copy .env.example .env
        echo [SUCCESS] .env file created
        echo [WARNING] Please update .env file with your configuration before proceeding
        pause
        exit /b 1
    ) else (
        echo [ERROR] .env.example not found!
        pause
        exit /b 1
    )
)

REM Check if Docker is installed
docker --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Docker is not installed. Please install Docker Desktop first.
    pause
    exit /b 1
)

REM Check if Docker Compose is available
docker compose version >nul 2>&1
if errorlevel 1 (
    docker-compose --version >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Docker Compose is not installed.
        pause
        exit /b 1
    ) else (
        set COMPOSE_CMD=docker-compose
    )
) else (
    set COMPOSE_CMD=docker compose
)

REM Parse command line arguments
set ENVIRONMENT=%1
set COMMAND=%2

if "%ENVIRONMENT%"=="" set ENVIRONMENT=development
if "%COMMAND%"=="" set COMMAND=up

echo [INFO] Environment: %ENVIRONMENT%
echo [INFO] Command: %COMMAND%
echo.

REM Set compose file based on environment
if "%ENVIRONMENT%"=="production" (
    set COMPOSE_FILE=docker-compose.prod.yml
) else (
    set COMPOSE_FILE=docker-compose.yml
)

REM Execute commands
if "%COMMAND%"=="up" goto :up
if "%COMMAND%"=="down" goto :down
if "%COMMAND%"=="restart" goto :restart
if "%COMMAND%"=="logs" goto :logs
if "%COMMAND%"=="build" goto :build
if "%COMMAND%"=="ps" goto :ps
if "%COMMAND%"=="clean" goto :clean
if "%COMMAND%"=="shell" goto :shell
if "%COMMAND%"=="redis-cli" goto :redis_cli
if "%COMMAND%"=="health" goto :health
goto :usage

:up
    echo [INFO] Starting services...
    %COMPOSE_CMD% -f %COMPOSE_FILE% up -d
    echo.
    echo [SUCCESS] Services started!
    echo.
    echo [INFO] Application: http://localhost:8000
    echo [INFO] API Docs: http://localhost:8000/docs
    echo [INFO] Redis: localhost:6379
    echo.
    echo [INFO] View logs: deploy.bat %ENVIRONMENT% logs
    goto :end

:down
    echo [INFO] Stopping services...
    %COMPOSE_CMD% -f %COMPOSE_FILE% down
    echo [SUCCESS] Services stopped!
    goto :end

:restart
    echo [INFO] Restarting services...
    %COMPOSE_CMD% -f %COMPOSE_FILE% restart
    echo [SUCCESS] Services restarted!
    goto :end

:logs
    echo [INFO] Viewing logs (Ctrl+C to exit)...
    %COMPOSE_CMD% -f %COMPOSE_FILE% logs -f
    goto :end

:build
    echo [INFO] Building images...
    %COMPOSE_CMD% -f %COMPOSE_FILE% build --no-cache
    echo [SUCCESS] Images built!
    goto :end

:ps
    echo [INFO] Service status:
    %COMPOSE_CMD% -f %COMPOSE_FILE% ps
    goto :end

:clean
    echo [WARNING] This will remove all containers, volumes, and images
    set /p CONFIRM="Are you sure? (y/N): "
    if /i "%CONFIRM%"=="y" (
        echo [INFO] Cleaning up...
        %COMPOSE_CMD% -f %COMPOSE_FILE% down -v --rmi all
        echo [SUCCESS] Cleanup complete!
    ) else (
        echo [INFO] Cleanup cancelled
    )
    goto :end

:shell
    echo [INFO] Opening shell in app container...
    %COMPOSE_CMD% -f %COMPOSE_FILE% exec app /bin/bash
    goto :end

:redis_cli
    echo [INFO] Opening Redis CLI...
    %COMPOSE_CMD% -f %COMPOSE_FILE% exec redis redis-cli
    goto :end

:health
    echo [INFO] Checking service health...
    echo.
    
    REM Check Redis
    %COMPOSE_CMD% -f %COMPOSE_FILE% exec -T redis redis-cli ping >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Redis is unhealthy
    ) else (
        echo [SUCCESS] Redis is healthy
    )
    
    REM Check App
    curl -f http://localhost:8000/api/v1/health >nul 2>&1
    if errorlevel 1 (
        echo [ERROR] Application is unhealthy
    ) else (
        echo [SUCCESS] Application is healthy
    )
    
    echo.
    echo [INFO] Cache statistics:
    curl -s http://localhost:8000/api/v1/cache/stats
    echo.
    goto :end

:usage
    echo Usage: deploy.bat [environment] [command]
    echo.
    echo Environments:
    echo   development (default) - Use docker-compose.yml
    echo   production           - Use docker-compose.prod.yml
    echo.
    echo Commands:
    echo   up        - Start services (default)
    echo   down      - Stop services
    echo   restart   - Restart services
    echo   logs      - View logs
    echo   build     - Build images
    echo   ps        - Show service status
    echo   clean     - Remove all containers, volumes, and images
    echo   shell     - Open shell in app container
    echo   redis-cli - Open Redis CLI
    echo   health    - Check service health
    echo.
    echo Examples:
    echo   deploy.bat development up
    echo   deploy.bat production build
    echo   deploy.bat development logs
    echo.
    goto :end

:end
    pause
