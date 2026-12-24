FROM apache/airflow:3.4.1-python3.12

# Provider à la version testée par Airflow 3.4.1 ; pytest pour tester le DAG dans l'image.
RUN curl -fsSL -o /tmp/constraints.txt \
      https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.12.txt \
    && pip install --no-cache-dir --constraint /tmp/constraints.txt \
      "apache-airflow==3.4.1" apache-airflow-providers-databricks pytest

# Le projet et dbt ont leur propre environnement : leurs versions diffèrent de celles d'Airflow.
# Les versions viennent de uv.lock, donc les fichiers générés sont les mêmes que sur le PC.
ENV UV_PROJECT_ENVIRONMENT=/home/airflow/project-venv
WORKDIR /opt/mobile-money
COPY --chown=airflow:0 pyproject.toml uv.lock ./
RUN uv sync --frozen --no-cache --no-default-groups --group dbt --no-install-project

RUN mkdir -p /opt/airflow/auth
WORKDIR /opt/airflow
