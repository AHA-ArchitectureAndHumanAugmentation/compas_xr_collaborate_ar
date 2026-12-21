from compas_model.models import Model
from compas_timber.planning import BuildingPlan
from compas_timber.planning import Step

from compas_xr.project.model_extensions import ModelExtensions


class BuildingPlanExtensions:
    """
    Extensions for the [BuildingPlan][] class.

    This class provides functionalities to create a building plan from a COMPAS model.
    """

    # TODO: This makes the building plan in a very manual way
    # TODO: but this needs to be resolved in tandem with building plan revisions.
    def create_buildingplan_from_model(
        self,
        model: Model,
        data_type: int,
        robot_guids: list[str] = None,
        priority_guids_lists: list[list[str]] = None,
        sequenced_guids: list[str] = None,
    ) -> BuildingPlan:
        """
        Create a [BuildingPlan][] with one step for each element of the model.

        Parameters
        ----------
        model
            The model that you want to generate the building plan for. Any COMPAS model, so also a TimberModel.
        data_type
            List index of which data type will be loaded on the application side [0: 'Cylinder', 1: 'Box', 2: 'ObjFile']
        robot_guids
            List of element GUIDs that are intended to be built by the robot. All others are built by a human.
        priority_guids_lists
            List in assembly order of lists of element GUIDs that can be built in parallel.
        sequenced_guids
            List of element GUIDs in the order they should be built. Defaults to all elements in the order of the model.

        Returns
        -------
        [BuildingPlan][]
            The building plan generated from the model.

        """
        data_type_list = ["0.Cylinder", "1.Box", "2.ObjFile"]
        elements = ModelExtensions().get_elements(model)
        building_plan = BuildingPlan()

        for guid in sequenced_guids or elements:
            step = Step([guid], location=elements[guid].frame, geometry=data_type_list[data_type])
            # TODO: These are unused for now, but are expected on the application side
            step.instructions = ["none"]
            step.elements_held = [0]
            step.actor = "ROBOT" if guid in (robot_guids or []) else "HUMAN"

            for i, guids_list in enumerate(priority_guids_lists or []):
                if guid in guids_list:
                    step.priority = i
                    break
            building_plan.add_step(step)

        return building_plan
