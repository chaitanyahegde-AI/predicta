"""COSTRA: predictive analytics for software project budget optimisation."""

from flask import Flask

from costra import formatting


def create_app() -> Flask:
    app = Flask(__name__)
    formatting.register(app)

    from costra.views import bp

    app.register_blueprint(bp)
    return app
