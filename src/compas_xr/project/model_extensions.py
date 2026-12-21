import os

from compas.datastructures import Assembly
from compas.datastructures import Mesh
from compas.datastructures import Part
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Transformation
from compas.geometry import Vector
from compas_model.elements import Element
from compas_model.elements import Group
from compas_model.models import Model


class ModelExtensions:
    """
    ModelExtensions is a class for extending the functionality of a COMPAS model.

    The ModelExtensions class provides additional functionalities such as exporting elements as .obj files
    and creating a frame assembly from a list of [Frame][] with a specific data structure
    for localization information. It works for any COMPAS model, so also for a TimberModel.
    """

    def get_elements(self, model: Model) -> dict[str, Element]:
        """
        Get the elements of a model by GUID.

        Groups are left out, because they have no geometry of their own.

        Parameters
        ----------
        model
            The model that you want to get the elements from.

        Returns
        -------
        dict[str, Element]
            The elements by GUID, in the order of the model.
        """
        return {str(element.guid): element for element in model.elements() if not isinstance(element, Group)}

    def export_model_objs(self, model: Model, folder_path: str, new_folder_name: str, z_to_y_remap: bool = False) -> None:
        """
        Export the elements of a model as `<guid>.obj` files to a folder path.

        Parameters
        ----------
        model
            The model that you want to export elements from.
        folder_path
            The path in which you would like to create a storage folder.
        new_folder_name
            The name of the folder you would like to create.
        z_to_y_remap
            A boolean that determines if the z-axis should be remapped to the y-axis for `.obj` export.
        """
        target_folder_path = os.path.join(folder_path, new_folder_name)
        if not os.path.exists(target_folder_path):
            os.makedirs(target_folder_path)

        if z_to_y_remap:
            frame = Frame(Point(0, 0, 0), Vector.Xaxis(), Vector.Zaxis())
        else:
            frame = Frame.worldXY()

        for guid, element in self.get_elements(model).items():
            # Elements have a Mesh or a Brep. compas_timber has its own Brep class, so check for the Mesh.
            geometry = element.modelgeometry
            if isinstance(geometry, Mesh):
                mesh = geometry
            else:
                mesh = Mesh()
                for brep_mesh in geometry.to_meshes():
                    mesh.join(brep_mesh)

            mesh_transformed = mesh.transformed(Transformation.from_frame_to_frame(element.frame, frame))
            mesh_transformed.to_obj(os.path.join(target_folder_path, "{}.obj".format(guid)))

    def create_qr_assembly(self, qr_frames: list[Frame]) -> Assembly:
        """
        Create a frame assembly from a list of [Frame][] with a specific data structure for localization.

        Parameters
        ----------
        qr_frames
            A list of frames at specific locations for localization data.

        Returns
        -------
        Assembly
            The constructed database reference.

        """
        assembly = Assembly()
        for i, frame in enumerate(qr_frames):
            name = "QR_{}".format(i)
            part = Part(name=name, frame=frame, shape=frame)
            assembly.add_part(part)
        return assembly
