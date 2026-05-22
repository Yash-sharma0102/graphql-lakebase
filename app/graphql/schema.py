import strawberry
from app.graphql.resolvers import Query
from app.graphql.mutation_resolvers import Mutation

schema = strawberry.Schema(query=Query, mutation=Mutation)
