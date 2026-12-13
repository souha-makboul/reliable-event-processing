
pipeline {
    // Use any available Jenkins agent.
    agent any

    // Avoid starting overlapping builds of this project.
    options {
        disableConcurrentBuilds()
        timestamps()
    }

    stages {

        // STAGE 1: Retrieve the latest source code.
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        // STAGE 2: Verify Python and prepare the environment.
        stage('Environment Setup') {
            steps {
                sh 'python3 --version'
                sh 'python3 -m pip --version'

                // Create an isolated Python environment.
                sh 'python3 -m venv .venv'
            }
        }

        // STAGE 3: Install the dependencies required by the project.
        stage('Install Dependencies') {
            steps {
                sh '.venv/bin/python -m pip install --upgrade pip'
                sh '.venv/bin/python -m pip install -r requirements.txt'
            }
        }

        // STAGE 4: Verify that database configuration is available.
        stage('Database Configuration') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'database-url',
                        variable: 'DATABASE_URL'
                    )
                ]) {
                    sh '''
                        .venv/bin/python -c "
import os
from sqlalchemy.engine import make_url

url = make_url(os.environ['DATABASE_URL'])
assert url.drivername == 'postgresql+pg8000', 'Unexpected database driver'
assert url.database == 'event_platform', 'Unexpected database name'

print('Database configuration is valid.')
"
                    '''
                }
            }
        }

        // STAGE 5: Run the event service unit tests.
        stage('Unit Tests') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'database-url',
                        variable: 'DATABASE_URL'
                    )
                ]) {
                    sh '''
                        .venv/bin/python -m pytest \
                            tests/test_event_service.py \
                            -v \
                            --junitxml=unit-test-results.xml
                    '''
                }
            }

            post {
                always {
                    junit testResults: 'unit-test-results.xml',
                          allowEmptyResults: true
                }
            }
        }

        // STAGE 6: Run the FastAPI endpoint tests.
        stage('API Tests') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'database-url',
                        variable: 'DATABASE_URL'
                    )
                ]) {
                    sh '''
                        .venv/bin/python -m pytest \
                            tests/test_events_api.py \
                            -v \
                            --junitxml=api-test-results.xml
                    '''
                }
            }

            post {
                always {
                    junit testResults: 'api-test-results.xml',
                          allowEmptyResults: true
                }
            }
        }

        // STAGE 7: Confirm that all project tests pass together.
        stage('Full Test Suite') {
            steps {
                withCredentials([
                    string(
                        credentialsId: 'database-url',
                        variable: 'DATABASE_URL'
                    )
                ]) {
                    sh '''
                        .venv/bin/python -m pytest \
                            -v \
                            --junitxml=full-test-results.xml
                    '''
                }
            }

            post {
                always {
                    junit testResults: 'full-test-results.xml',
                          allowEmptyResults: true
                }
            }
        }
    }

    // Report the overall pipeline outcome.
    post {
        success {
            echo 'All pipeline stages and tests passed successfully!'
        }

        failure {
            echo 'Pipeline failed. Check the stage logs and test reports.'
        }

        always {
            echo 'CI pipeline execution completed.'
        }
    }
}
