import os
from codecs import open
from setuptools import setup, find_packages


here = os.path.abspath(os.path.dirname(__file__))

with open(os.path.join(here, 'README.rst'), 'r', 'utf-8') as handle:
    readme = handle.read()

setup(
    name='neo4j-filters',
    version='0.1.0',
    description='A library to filter Neo4j Cypher queries.',
    long_description=readme,
    long_description_content_type='text/x-rst',
    author='FoxAlfaBravo',
    url='https://github.com/foxalfabravo/neo4j-filters',
    packages=find_packages(exclude=['test', 'test.*']),
    python_requires='>=3.7',
    install_requires=['neo4j>=5.28.1', 'six>=1.10.0'],
    extras_require={
        'dev': [
            'pytest>=4.6.9',
            'coverage~=5.0.4',
            'flake8',
            'restructuredtext-lint',
            'Pygments',
            'coverage-conditional-plugin',
        ],
    },
    zip_safe=True,
    license='MIT License',
    classifiers=[
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python",
        "Programming Language :: Python :: 3.11",
        "Topic :: Database",
        "Topic :: Database :: Front-Ends",
        "Topic :: Software Development :: Libraries :: Python Modules",
    ]
)
