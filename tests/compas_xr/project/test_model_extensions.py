import json

import pytest
from compas.data import json_dumps
from compas.geometry import Frame
from compas.geometry import Translation
from compas_model.elements import BeamElement
from compas_model.models import Model
from compas_timber.connections import LMiterJoint
from compas_timber.elements import Beam
from compas_timber.model import TimberModel

from compas_xr.project import BuildingPlanExtensions
from compas_xr.project import ModelExtensions
from compas_xr.project import ProjectManager


def plain_model():
    model = Model()
    group = model.add_group("group")
    model.add_element(BeamElement(transformation=Translation.from_vector([5, 0, 0])), parent=group)
    model.add_element(BeamElement(transformation=Translation.from_vector([8, 0, 0])), parent=group)
    return model


def timber_model():
    model = TimberModel()
    beam_a = Beam(Frame([0, 0, 0], [1, 0, 0], [0, 1, 0]), length=1.0, width=0.06, height=0.1)
    beam_b = Beam(Frame([0, 0, 0], [0, 1, 0], [0, 0, 1]), length=1.0, width=0.06, height=0.1)
    model.add_element(beam_a)
    model.add_element(beam_b)
    LMiterJoint.create(model, beam_a, beam_b)
    return model


@pytest.fixture(params=[plain_model, timber_model])
def model(request):
    return request.param()


def test_building_plan(model):
    first, second = ModelExtensions().get_elements(model)

    plan = BuildingPlanExtensions().create_buildingplan_from_model(model, 2, robot_guids=[second], priority_guids_lists=[[first], [second]])
    assert [(step.element_ids, step.__data__["actor"], step.priority) for step in plan] == [([first], "HUMAN", 0), ([second], "ROBOT", 1)]

    plan = BuildingPlanExtensions().create_buildingplan_from_model(model, 2, sequenced_guids=[second, first])
    assert [step.element_ids for step in plan] == [[second], [first]]


def test_project_data_and_state(model):
    elements = ModelExtensions().get_elements(model)
    first, second = elements
    plan = BuildingPlanExtensions().create_buildingplan_from_model(model, 2, robot_guids=[second])
    plan.steps[1].is_built = True

    manager = ProjectManager.__new__(ProjectManager)  # no Firebase needed here
    data = manager.create_project_data_from_compas(model, plan, [Frame.worldXY()])
    assert list(data["elements"]) == [first, second]
    assert ("joints" in data) == isinstance(model, TimberModel)

    class Database:
        def get_data(self, path):
            assert path == "project/building_plan/data"
            return json.loads(json_dumps(data))["building_plan"]["data"]

    manager.database = Database()
    last_built_index, locations, built_human, unbuilt_human, built_robot, unbuilt_robot = manager.visualize_project_state(model, "project")
    assert last_built_index is None
    assert locations == [elements[first].frame, elements[second].frame]
    assert (built_human, unbuilt_human, built_robot, unbuilt_robot) == ([], [elements[first]], [elements[second]], [])


def test_export_model_objs(tmp_path):
    # Only the plain Model: a TimberModel needs Rhino, or another geometry kernel, for its geometry
    model = plain_model()
    ModelExtensions().export_model_objs(model, str(tmp_path), "objs")
    assert sorted(path.stem for path in (tmp_path / "objs").iterdir()) == sorted(ModelExtensions().get_elements(model))
