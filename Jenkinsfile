
pipeline {
    // Use any available Jenkins agent.
    agent any

    stages {
        stage('Checkout') {
            steps {
                // Retrieve the source code from GitHub.
                checkout scm
            }
        }

        stage('Check Python') {
            steps {
                // Verify Python and pip are available.
                sh 'python3 --version'
                sh 'python3 -m pip --version'
            }
        }

        stage('Install Dependencies') {
            steps {
                // Create an isolated Python environment.
                sh 'python3 -m venv .venv'

                // Install the project dependencies.
                sh '.venv/bin/python -m pip install --upgrade pip'
                sh '.venv/bin/python -m pip install -r requirements.txt'
            }
        }

        stage('Run Tests') {
            steps {
                // Retrieve the database URL securely from Jenkins Credentials.
                withCredentials([
                    string(
                        credentialsId: 'database-url',
                        variable: 'DATABASE_URL'
                    )
                ]) {
                    // DATABASE_URL is available to the test process.
                    // Jenkins masks recognized secret values in console output.
                    sh '.venv/bin/python -m pytest -v'
                }
            }
        }
    }

    post {
        // Report the pipeline outcome.
        success {
            echo 'All tests passed successfully!'
        }

        failure {
            echo 'The pipeline failed. Check the stage logs.'
        }

        always {
            echo 'CI pipeline execution completed.'
        }
    }
    
}
