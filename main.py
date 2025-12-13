from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from jwt import ExpiredSignatureError

from application.admin.super_admin import create_super_admin_if_not_exists
from application.config.database.datasource import DataSource
from application.config.route.route_config import setup_routes
from application.exception.custom_exception import ClientException, AuthenticationException
from application.exception.exception_handler import CustomExceptionHandler
from application.middleware.auth_middleware import AuthMiddleware
from application.middleware.cors_middleware import add_cors_middleware
from application.scheduler.overdue_checker import OverDueCheckerService
from application.scheduler.scheduler_service import scheduler


@asynccontextmanager
async def lifespan(app: FastAPI):
    await initialize_database()
    await create_super_admin()
    await start_scheduler()
    yield


app = FastAPI(title='Library Management', description='Library API', version='v1', lifespan=lifespan)

app.add_exception_handler(ClientException, CustomExceptionHandler.client_exception_handler)  # Type:ignore
app.add_exception_handler(AuthenticationException,
                          CustomExceptionHandler.authentication_exception_handler)  # Type:ignore
app.add_exception_handler(HTTPException, CustomExceptionHandler.http_exception_handler)  # Type:ignore
app.add_exception_handler(Exception, CustomExceptionHandler.general_exception_handler)
app.add_middleware(AuthMiddleware)  # Type:ignore
add_cors_middleware(app)  # Type:ignore

@app.get("/")
async def root():
    return {"message": "Hello World"}


@app.get("/hello/{name}")
async def say_hello(name: str):
    return {"message": f"Hello {name}"}


async def initialize_database():
    database_engine = DataSource.get_async_db_engine()
    await DataSource.check_db_connection(database_engine)


async def create_super_admin():
    await create_super_admin_if_not_exists()


async def start_scheduler():

    scheduler.start()

    # # Run every 1 hour
    # scheduler.add_job(run_overdue_job, "interval", hours=1)

    # Run every 5 seconds (for testing only)
    scheduler.add_job(run_overdue_job, "interval", seconds=5)


async def run_overdue_job():

    over_due_service = OverDueCheckerService()

    await over_due_service.check_overdue_books()


setup_routes(app)
