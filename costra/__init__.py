"""COSTRA: predictive analytics for software project budget optimisation."""

from flask import Flask

from costra import formatting


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    formatting.register(app)

    from costra.services import store

    store.init(app.instance_path)

    import threading

    from costra import banner
    from costra.ml import models as ml

    ml.init(app.instance_path)
    # The debug reloader's watcher process never serves pages: skip training there.
    if not banner.is_reloader_watcher():
        training = threading.Thread(target=ml.state, daemon=True)
        training.start()
        if banner.should_show():
            banner.show(training, banner.startup_summary())

    from costra.views import bp

    app.register_blueprint(bp)

    @app.errorhandler(404)
    def not_found(_e):
        from flask import render_template

        return render_template("error.html", page_title="Not found", code=404,
                               message="That page or project doesn’t exist."), 404

    @app.errorhandler(500)
    def server_error(_e):
        from flask import render_template

        return render_template("error.html", page_title="Something went wrong", code=500,
                               message="Something went wrong on our side. Try again in a moment."), 500

    return app
