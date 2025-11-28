import importlib
from pathlib import Path

routes = Path(__file__).parent.glob("*/route.py")

routers = []

for route in routes:
    module_name = f"{__name__}.{route.parent.name}.route"
    module = importlib.import_module(module_name)
    if hasattr(module, "router"):
        routers.append(module.router)
